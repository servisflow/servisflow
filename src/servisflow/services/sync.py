"""Teknisyen telefonunun kuyruğu: öğelerin sunucuda işlenmesi (UC-14; FR-27,
FR-28; BR-23, BR-24; KT-5, KT-5a; ADR-019).

Bulgu, sayaç başlatma, sayaç duraklatma ve "yapıldı" işareti telefonda bir
anahtarla kuyruğa girer ve buraya gelir; bağlantı varken de aynı yol
kullanılır. Sunucu son karar vericidir: atamayı, durumu ve iş kuralını kendi
kaydından denetler. Kurallar (biçimsel modeldeki adlarıyla):

- Ç1: kaydedilmiş anahtar ikinci kez etki etmez; ilk sonuç döner.
- Ç2: öğe yalnız teknisyenin kendi iş emrine ve izin veren durumda kaydedilir.
- Ç3: reddedilmiş anahtar yeniden gelirse yeniden değerlendirilir; sunucu
  reddedilmiş öğe için "kaydedildi" demez.
- Ç4: durum geçişi öğe türü değildir (`SyncKind`).
- Ç5: öğedeki atama güncel atama değilse reddedilir.
- Ç6: sayaç yalnız atanan teknisyende ve izin veren durumda çalışır.

Etki ve `sync_item` satırı aynı veritabanı işlemindedir; red hiçbir etki
yazmaz (iç içe işlem geri alınır).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from servisflow.repository.codes import (
    ApprovalStatus,
    SyncKind,
    SyncReason,
    SyncResult,
)

__all__ = ["SyncKind", "SyncReason", "SyncResult"]
from servisflow.repository.models import (
    LineItem,
    SyncItem,
    TimeEntry,
    WorkOrder,
)
from servisflow.services import findings
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import ConflictError, ValidationError
from servisflow.services.workflow import TIMER_STATUSES, Status

# KT-5a: öğe türüne göre izin veren durumlar. Bulgu, kodlanmış UC-05 ile
# aynıdır (Teşhis, İşlemde); sayaç duraklatma her durumda kabul edilir.
ALLOWED: dict[SyncKind, tuple[Status, ...] | None] = {
    SyncKind.FINDING: findings.FINDING_STATUSES,
    SyncKind.TIMER_START: TIMER_STATUSES,
    SyncKind.TIMER_PAUSE: None,
    SyncKind.DONE: (Status.IN_PROGRESS, Status.AWAITING_APPROVAL),
}
TIMER_KINDS = (SyncKind.TIMER_START, SyncKind.TIMER_PAUSE)
CLOCK_SKEW = timedelta(minutes=5)

NOT_FOUND = "İş emri bulunamadı."
REASSIGNED = "İş emri başka bir teknisyene atandı ya da atama değişti."
STATUS_DENIED = "İş emri artık {status} durumunda; bu işlem yapılamaz."
TIME_INVALID = (
    "Telefonun saati geçersiz: zaman gelecekte ya da iş emrinin açılışından önce."
)
STALE_TIMER = "Bu sayaç öğesi telefondaki daha yeni bir sayaç öğesinden eski."
LINE_INVALID = "Yalnız bu iş emrinin onaylı kalemi yapıldı işaretlenir."
KEY_TAKEN = "Bu anahtar başka bir personelin öğesine ait."

STATUS_LABELS = {
    Status.OPEN: "Açık",
    Status.DIAGNOSIS: "Teşhis",
    Status.AWAITING_APPROVAL: "Onay bekliyor",
    Status.IN_PROGRESS: "İşlemde",
    Status.AWAITING_PARTS: "Parça bekliyor",
    Status.READY: "Teslime hazır",
    Status.DELIVERED: "Teslim edildi",
    Status.CANCELLED: "İptal",
}


@dataclass(frozen=True)
class SyncInput:
    """Telefonun gönderdiği öğe. `assignment_id` telefonun öğeyi eklerken
    gördüğü atamadır; `sequence` telefondaki sıra numarasıdır."""

    key: str
    kind: SyncKind
    work_order_id: int
    assignment_id: int
    sequence: int
    client_time: datetime
    color: str | None = None
    note: str | None = None
    check_item_id: int | None = None
    photos: tuple[bytes | BinaryIO, ...] = ()
    line_id: int | None = None


@dataclass(frozen=True)
class SyncOutcome:
    key: str
    result: SyncResult
    reason: SyncReason | None
    message: str | None


class _Rejected(Exception):
    def __init__(self, reason: SyncReason, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message


def _utc(moment: datetime) -> datetime:
    local = moment if moment.tzinfo else moment.replace(tzinfo=ISTANBUL)
    return local.astimezone(timezone.utc)


# --- Etkiler --------------------------------------------------------------------


def _client_time(clock: Clock, work_order: WorkOrder, item: SyncInput) -> datetime:
    """Telefon zamanı geleceğe ya da açılıştan öncesine düşemez (ADR-019)."""
    moment = _utc(item.client_time)
    if moment > clock.now() + CLOCK_SKEW or moment < work_order.opened_at:
        raise _Rejected(SyncReason.RULE, TIME_INVALID)
    return min(moment, clock.now())


def _reject_stale_timer(session: Session, actor: Actor, item: SyncInput) -> None:
    """Açık kararın önerilen kuralı: teknisyenin son uygulanan sayaç
    öğesinden eski sıra numaralı sayaç öğesi reddedilir."""
    newest = session.scalar(
        select(func.max(SyncItem.sequence)).where(
            SyncItem.technician_id == actor.staff_id,
            SyncItem.kind.in_(TIMER_KINDS),
            SyncItem.result == SyncResult.SAVED,
        )
    )
    if newest is not None and item.sequence < newest:
        raise _Rejected(SyncReason.RULE, STALE_TIMER)


def _start(session: Session, actor: Actor, work_order: WorkOrder, at: datetime):
    """Yeni sayaç başlarsa teknisyenin çalışan sayacı duraklar (BR-24)."""
    running = session.scalar(
        select(TimeEntry).where(
            TimeEntry.technician_id == actor.staff_id, TimeEntry.ended_at.is_(None)
        )
    )
    if running is not None and running.work_order_id == work_order.id:
        return
    if running is not None:
        running.ended_at = max(at, running.started_at)
        session.flush()
    session.add(
        TimeEntry(
            work_order_id=work_order.id, technician_id=actor.staff_id, started_at=at
        )
    )


def _pause(session: Session, actor: Actor, work_order: WorkOrder, at: datetime):
    """Sayaç çalışmıyorsa değişiklik olmaz (KT-5a)."""
    running = session.scalar(
        select(TimeEntry).where(
            TimeEntry.technician_id == actor.staff_id,
            TimeEntry.work_order_id == work_order.id,
            TimeEntry.ended_at.is_(None),
        )
    )
    if running is not None:
        running.ended_at = max(at, running.started_at)


def _done(session: Session, clock: Clock, actor: Actor, work_order, item):
    line = item.line_id and session.get(LineItem, item.line_id)
    if (
        not line
        or line.work_order_id != work_order.id
        or line.approval_status != ApprovalStatus.APPROVED
    ):
        raise _Rejected(SyncReason.RULE, LINE_INVALID)
    if line.done_at is None:
        line.done_at, line.done_by_id = clock.now(), actor.staff_id


def _effect(session: Session, clock: Clock, actor: Actor, work_order, item):
    if item.kind == SyncKind.FINDING:
        findings.add_finding(
            session,
            clock,
            actor,
            work_order.id,
            item.color,
            item.note,
            list(item.photos),
            item.check_item_id,
        )
    elif item.kind == SyncKind.DONE:
        _done(session, clock, actor, work_order, item)
    else:
        _reject_stale_timer(session, actor, item)
        at = _client_time(clock, work_order, item)
        step = _start if item.kind == SyncKind.TIMER_START else _pause
        step(session, actor, work_order, at)
    session.flush()


# --- KT-5 ----------------------------------------------------------------------------


def _check(work_order: WorkOrder | None, actor: Actor, item: SyncInput) -> WorkOrder:
    """KT-5 sütun 2 ve 3: güncel atama ve izin veren durum (Ç2, Ç5)."""
    if work_order is None:
        raise _Rejected(SyncReason.RULE, NOT_FOUND)
    if (
        work_order.technician_id != actor.staff_id
        or work_order.assignment_id != item.assignment_id
    ):
        raise _Rejected(SyncReason.REASSIGNED, REASSIGNED)
    allowed = ALLOWED[item.kind]
    if allowed is not None and work_order.status not in allowed:
        label = STATUS_LABELS[Status(work_order.status)]
        raise _Rejected(SyncReason.STATUS, STATUS_DENIED.format(status=label))
    return work_order


def _record(session, clock, actor, item, existing, outcome) -> SyncOutcome:
    row = existing or SyncItem(key=item.key, technician_id=actor.staff_id)
    row.work_order_id, row.kind = item.work_order_id, item.kind
    row.assignment_id, row.sequence = item.assignment_id, item.sequence
    row.client_time, row.received_at = _utc(item.client_time), clock.now()
    row.result, row.reason = outcome.result, outcome.reason
    row.message = outcome.message and outcome.message[:300]
    session.add(row)
    session.flush()
    return outcome


def apply_item(
    session: Session, clock: Clock, actor: Actor, item: SyncInput
) -> SyncOutcome:
    """Bir öğeyi KT-5'e göre işler. Kaydedilen öğenin etkisi ve kaydı aynı
    işlemdedir; red etki yazmaz ve nedeni kaydedilir."""
    require(actor, Action.ADD_FINDING)
    existing = session.scalar(select(SyncItem).where(SyncItem.key == item.key))
    if existing is not None and existing.technician_id != actor.staff_id:
        raise ConflictError(KEY_TAKEN)
    if existing is not None and existing.result == SyncResult.SAVED:
        return SyncOutcome(item.key, SyncResult.SAVED, None, None)
    work_order = session.get(WorkOrder, item.work_order_id)
    try:
        with session.begin_nested():
            _effect(session, clock, actor, _check(work_order, actor, item), item)
    except _Rejected as rejected:
        outcome = SyncOutcome(
            item.key, SyncResult.REJECTED, rejected.reason, rejected.message
        )
    except (ValidationError, ConflictError) as error:
        outcome = SyncOutcome(
            item.key, SyncResult.REJECTED, SyncReason.RULE, str(error)
        )
    else:
        outcome = SyncOutcome(item.key, SyncResult.SAVED, None, None)
    return _record(session, clock, actor, item, existing, outcome)


# --- Sayaç görünümü -----------------------------------------------------------------


@dataclass(frozen=True)
class TimerView:
    """İşteki çalışma süresi (FR-27): kapanmış aralıklar ve çalışan sayaç."""

    running_since: datetime | None
    seconds: int


def timer_view(
    session: Session, clock: Clock, work_order_id: int, staff_id: int
) -> TimerView:
    """Yetkiyi çağıran görünüm denetler (`job_view`)."""
    total = timedelta()
    running = None
    for entry in session.scalars(
        select(TimeEntry).where(TimeEntry.work_order_id == work_order_id)
    ):
        end = entry.ended_at or clock.now()
        total += max(end - entry.started_at, timedelta())
        if entry.ended_at is None and entry.technician_id == staff_id:
            running = entry.started_at
    return TimerView(running, int(total.total_seconds()))
