"""İş emri durum makinesi (ADR-010, BR-12, FR-07).

`TRANSITIONS` BR-12'deki "Durum geçişlerini kim tetikler" tablosudur; yönetici
danışmanın her tetikleyicisine sahiptir. Başlangıç (kabulden Açık'a) ve
bitiş satırları geçiş değildir. Kapanış ve onay sonrası geçişler `SYSTEM`'dir:
`close_work_order` ve müşteri kararı kendi denetimlerinden sonra bu fonksiyonu
`SYSTEM` ile çağırır. `status` alanına bu modül dışında yazılmaz.
"""

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import exists, func, select, update
from sqlalchemy.orm import Session

from servisflow.repository.codes import ApprovalStatus, Status
from servisflow.repository.models import (
    CLOSED_STATUSES,
    LineItem,
    StatusChange,
    WorkOrder,
    TimeEntry,
)
from servisflow.services.access import (
    SYSTEM,
    Action,
    Actor,
    Role,
    System,
    require,
    require_assigned,
)
from servisflow.services.clock import Clock
from servisflow.services.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.text import clean_text

Guard = Callable[[Session, WorkOrder, str | None], None]

REASON_MAX = 200  # YN-06
NOT_FOUND = "İş emri bulunamadı."
NOT_ALLOWED = "Bu durum geçişine izin verilmiyor."
NOT_YOUR_TRIGGER = "Bu durum geçişini yapma yetkiniz yok."
STALE = "İş emrinin durumu başka bir işlemle değişti. Sayfayı yenileyin."
REASON_INVALID = f"İptal için 1–{REASON_MAX} karakter arası bir gerekçe yazın."

_DESK = frozenset({Role.MANAGER, Role.ADVISOR})
_DESK_AND_TECH = frozenset({Role.MANAGER, Role.ADVISOR, Role.TECHNICIAN})
_TECH = frozenset({Role.TECHNICIAN})
_SYSTEM = frozenset({SYSTEM})

TRANSITIONS: dict[tuple[Status, Status], frozenset[Role | System]] = {
    (Status.OPEN, Status.DIAGNOSIS): _DESK,
    (Status.OPEN, Status.IN_PROGRESS): _DESK,
    (Status.DIAGNOSIS, Status.IN_PROGRESS): _TECH,
    (Status.DIAGNOSIS, Status.AWAITING_APPROVAL): _SYSTEM,
    (Status.IN_PROGRESS, Status.AWAITING_APPROVAL): _SYSTEM,
    (Status.AWAITING_APPROVAL, Status.IN_PROGRESS): _SYSTEM,
    # Onay isteğini geri çekme: hepsi ertelendi (UC-06 7a) ya da müşteri
    # karar vermeden önce istek düzeltilecek (ör. yanlış fiyat). Önerilen ve
    # ertelenen kalemler olduğu gibi kalır; link karar almaz.
    (Status.AWAITING_APPROVAL, Status.DIAGNOSIS): _DESK,
    (Status.IN_PROGRESS, Status.AWAITING_PARTS): _DESK_AND_TECH,
    (Status.AWAITING_PARTS, Status.IN_PROGRESS): _DESK_AND_TECH,
    (Status.IN_PROGRESS, Status.READY): _TECH,
    (Status.READY, Status.DELIVERED): _SYSTEM,
    (Status.OPEN, Status.CANCELLED): _DESK,
    (Status.DIAGNOSIS, Status.CANCELLED): _DESK,
    (Status.AWAITING_APPROVAL, Status.CANCELLED): _DESK,
}


def _has_line(session: Session, work_order: WorkOrder, status: ApprovalStatus) -> bool:
    return session.scalar(
        select(
            exists().where(
                LineItem.work_order_id == work_order.id,
                LineItem.approval_status == status,
            )
        )
    )


def _clean_reason(reason: str | None) -> str | None:
    """Verilen gerekçe her geçişte ortak metin denetiminden geçer: en fazla
    200 karakter, denetim karakteri yok (YN-06). Boş gerekçe yok sayılır."""
    if reason is None or not reason.strip():
        return None
    return clean_text(reason, 1, REASON_MAX, REASON_INVALID)


def _reason_required(session: Session, work_order: WorkOrder, reason: str | None):
    """İptalde gerekçe zorunludur (BR-12)."""
    if reason is None:
        raise ValidationError(REASON_INVALID)


def _no_proposed_line(session: Session, work_order: WorkOrder, reason: str | None):
    """Önerildi kalem varken "ek iş yok" ve "işler bitti" denemez (YN-02).

    Teslime hazır'dan Onay bekliyor'a geçiş yoktur; önerilen kalem orada
    karara bağlanamaz ve iş emri kapanamazdı (KT-3)."""
    if _has_line(session, work_order, ApprovalStatus.PROPOSED):
        raise ConflictError(
            "Önerilen kalem var. Önce onay isteyin ya da öneriyi geri çekin."
        )


def _no_approved_line(session: Session, work_order: WorkOrder, reason: str | None):
    """Onaylı kalem varken Onay bekliyor'dan iptal edilmez (BR-12)."""
    if _has_line(session, work_order, ApprovalStatus.APPROVED):
        raise ConflictError("Onaylı kalemi olan iş emri iptal edilemez.")


def _has_approved_line(session: Session, work_order: WorkOrder, reason: str | None):
    """En az bir onaylı kalem yoksa iş emri Onay bekliyor'da kalır (KT-1)."""
    if not _has_line(session, work_order, ApprovalStatus.APPROVED):
        raise ConflictError("Onaylı kalem olmadan işe başlanamaz.")


def priced_proposal(
    session: Session, work_order: WorkOrder, reason: str | None = None
) -> None:
    """Onay istemek için önerilen kalem olmalı ve her birinin fiyatı girilmiş
    olmalı (UC-06 2a, BR-10). Onay bekliyor'daki iş emrinde geçiş olmadığı
    için `request_approval` bu denetimi kendisi de çağırır."""
    unpriced = session.scalar(
        select(func.count()).where(
            LineItem.work_order_id == work_order.id,
            LineItem.approval_status == ApprovalStatus.PROPOSED,
            LineItem.unit_price_kurus.is_(None),
        )
    )
    if unpriced:
        raise ConflictError(
            f"Fiyatı girilmemiş {unpriced} önerilen kalem var."
            " Önce fiyatları girin, sonra onay isteyin."
        )
    if not _has_line(session, work_order, ApprovalStatus.PROPOSED):
        raise ConflictError("Onay istenecek önerilen kalem yok.")


def _technician_assigned(
    session: Session, work_order: WorkOrder, reason: str | None
) -> None:
    """Açık'tan çıkışı teknisyen ataması tetikler (BR-12); atama aynı işlemdedir."""
    if work_order.technician_id is None:
        raise ConflictError("Önce teknisyen atayın.")


GUARDS: dict[tuple[Status, Status], tuple[Guard, ...]] = {
    (Status.OPEN, Status.DIAGNOSIS): (_technician_assigned,),
    (Status.OPEN, Status.IN_PROGRESS): (_technician_assigned,),
    (Status.OPEN, Status.CANCELLED): (_reason_required,),
    (Status.DIAGNOSIS, Status.CANCELLED): (_reason_required,),
    (Status.AWAITING_APPROVAL, Status.CANCELLED): (
        _reason_required,
        _no_approved_line,
    ),
    (Status.DIAGNOSIS, Status.IN_PROGRESS): (_no_proposed_line,),
    (Status.DIAGNOSIS, Status.AWAITING_APPROVAL): (priced_proposal,),
    (Status.IN_PROGRESS, Status.AWAITING_APPROVAL): (priced_proposal,),
    (Status.IN_PROGRESS, Status.READY): (_no_proposed_line,),
    (Status.AWAITING_APPROVAL, Status.IN_PROGRESS): (_has_approved_line,),
}


def _load(session: Session, work_order_id: int) -> WorkOrder:
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    return work_order


def _check_roles(actor: Actor | System, allowed: frozenset[Role | System] | None):
    if not allowed:
        raise ConflictError(NOT_ALLOWED)
    if (actor.role if isinstance(actor, Actor) else actor) not in allowed:
        raise PermissionDeniedError(NOT_YOUR_TRIGGER)


def _check_trigger(actor: Actor | System, pair: tuple[Status, Status]) -> None:
    _check_roles(actor, TRANSITIONS.get(pair))


def _check_repeat(actor: Actor | System, to_status: Status) -> None:
    """Hedef durumdaki tekrar, o duruma herhangi bir geçişi tetikleyebilen
    içindir (iki sekme aynı geçişi yapar). Başkası için yetki hatasıdır."""
    _check_roles(
        actor,
        frozenset().union(
            *(roles for (_, to), roles in TRANSITIONS.items() if to == to_status)
        ),
    )


def _closing_values(to_status: Status, reason: str | None, now: datetime) -> dict:
    values = {"closed_at": now if to_status in CLOSED_STATUSES else None}
    if to_status == Status.CANCELLED:
        values["cancel_reason"] = reason
    return values


def transition(
    session: Session,
    clock: Clock,
    actor: Actor | System,
    work_order_id: int,
    to_status: Status,
    reason: str | None = None,
) -> WorkOrder:
    """Durumu tek koşullu güncellemeyle değiştirir ve geçmişe yazar (ADR-010).

    Zaten hedef durumdaysa ve yapan o duruma geçirebiliyorsa hiçbir şey
    yazılmaz (idempotent). Başka bir işlem durumu araya girip değiştirdiyse
    ConflictError. Yetkiyi TRANSITIONS denetler.
    """
    work_order = _load(session, work_order_id)
    if isinstance(actor, Actor):
        require_assigned(actor, work_order.technician_id)
    if work_order.status == to_status:
        _check_repeat(actor, to_status)
        return work_order
    from_status = Status(work_order.status)
    _check_trigger(actor, (from_status, to_status))
    reason = _clean_reason(reason)
    for guard in GUARDS.get((from_status, to_status), ()):
        guard(session, work_order, reason)
    now = clock.now()
    result = session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == work_order_id, WorkOrder.status == from_status)
        .values(status=to_status, **_closing_values(to_status, reason, now))
        .execution_options(synchronize_session=False)
    )
    session.refresh(work_order)
    if result.rowcount == 0:
        if work_order.status == to_status:
            return work_order
        raise ConflictError(STALE)
    session.add(
        StatusChange(
            work_order_id=work_order_id,
            from_status=from_status,
            to_status=to_status,
            staff_id=actor.staff_id if isinstance(actor, Actor) else None,
            reason=reason,
            changed_at=now,
        )
    )
    if to_status not in TIMER_STATUSES:
        pause_timers(session, work_order_id, now)
    session.flush()
    return work_order


# Sayacın çalışabildiği durumlar (BR-24, KT-5a). İş emri bunların dışına
# çıkınca ya da başka teknisyene geçince sunucu çalışan sayacı duraklatır.
TIMER_STATUSES = (Status.DIAGNOSIS, Status.IN_PROGRESS, Status.AWAITING_APPROVAL)


def pause_timers(session: Session, work_order_id: int, at: datetime) -> None:
    """İş emrindeki çalışan sayacı sunucu zamanıyla duraklatır (BR-24, Ç6).
    Çağıran işlemle aynı veritabanı işlemindedir."""
    for entry in session.scalars(
        select(TimeEntry).where(
            TimeEntry.work_order_id == work_order_id, TimeEntry.ended_at.is_(None)
        )
    ):
        entry.ended_at = max(at, entry.started_at)


def offer_round(session: Session, work_order_id: int) -> int | None:
    """Onay isteğinin turu: iş emrinin Onay bekliyor'a son girişinin geçmiş
    kaydı (BR-10). Karar, karar verenin gördüğü tur hâlâ geçerliyse yazılır:
    istek geri çekilip fiyat değişince yeniden istek yeni tur açar ve eski
    sayfanın kararı yazılmaz (biçimsel modelde D6). Onay istenmemişse None."""
    return session.scalar(
        select(func.max(StatusChange.id)).where(
            StatusChange.work_order_id == work_order_id,
            StatusChange.to_status == Status.AWAITING_APPROVAL,
        )
    )


def history(session: Session, actor: Actor, work_order_id: int) -> list[StatusChange]:
    """İş emrinin geçiş geçmişi, zaman sırasıyla (FR-07)."""
    require(actor, Action.VIEW_WORK_ORDER)
    work_order = _load(session, work_order_id)
    require_assigned(actor, work_order.technician_id)
    return list(
        session.scalars(
            select(StatusChange)
            .where(StatusChange.work_order_id == work_order_id)
            .order_by(StatusChange.changed_at, StatusChange.id)
        )
    )


def is_late(work_order: WorkOrder, now: datetime) -> bool:
    """Söz verilen zaman geçmiş ve iş emri kapanmamışsa "gecikti" (BR-15)."""
    return (
        work_order.promised_at is not None
        and now > work_order.promised_at
        and work_order.status not in CLOSED_STATUSES
    )
