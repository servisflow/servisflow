"""Teslim ve kapanış (UC-07; FR-14, FR-19, FR-32; BR-14, BR-22, BR-26; KT-3).

Danışman kapanış ekranında çıkış km'sini ve isteğe bağlı sonraki bakımı
girer; aracı teslim alan kişi adını yazar, beyanı onaylar ve imzasını çizer.
Kontrol listesi KT-3'tür: durum Teslime hazır, önerildi kalem yok, çıkış km'si
giriş km'sinden küçük değil, teslim alanın adı, beyanı ve imzası alındı.
Eksik madde varsa hiçbir şey yazılmaz ve eksiklerin hepsi KT-3 sırasıyla
söylenir (`ClosingIncomplete`).

Kapanış tek işlemdir (NFR-07): durum geçişi (`transition`, koşullu
güncelleme), geçmiş satırı, imza, servis fişi ve çıkış km okuması aynı
işlemde yazılır. Yazma kilidi istek başında alınır (`api/deps.py`); ikinci
kapanış isteği teslim edilmiş iş emrini görür ve reddedilir. Fişte iş emrine
tekil anahtar vardır; ikinci fiş veritabanında da durur. Fiş toplamları onaylı
kalemlerden `money` fonksiyonlarıyla hesaplanır; ertelenen kalem fişe girmez,
araç kartında "Ertelenen işler"de görünür (FR-15).
"""

import hashlib
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from servisflow.repository.codes import (
    ApprovalStatus,
    OdometerSource,
    SignerRole,
)
from servisflow.repository.models import (
    MAX_KM,
    Customer,
    Intake,
    LineItem,
    OdometerReading,
    ServiceSlip,
    Signature,
    Staff,
    Vehicle,
    WorkOrder,
)
from servisflow.services import money
from servisflow.services.access import SYSTEM, Action, Actor, require
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.photos import sanitize_signature
from servisflow.services.text import clean_text
from servisflow.services.workflow import Status, transition
from servisflow.services.workorders import LineView, line_amounts, totals

NAME_MAX = 100

NOT_FOUND = "İş emri bulunamadı."
NO_SLIP = "Bu iş emrinin servis fişi yok; iş emri henüz teslim edilmedi."
ALREADY_DELIVERED = "Bu iş emri zaten teslim edildi. Servis fişi gösteriliyor."
KM_OUT_INVALID = "Çıkış km'si 0–2.000.000 arasında bir tam sayı olmalıdır."
NAME_INVALID = f"Teslim alanın adını yazın (1–{NAME_MAX} karakter)."
NEXT_KM_INVALID = (
    "Sonraki bakım km'si çıkış km'sinden büyük olmalıdır (en çok 2.000.000)."
)
NEXT_DATE_INVALID = "Sonraki bakım tarihi teslim gününden sonra olmalıdır."


class ChecklistItem(StrEnum):
    """KT-3'ün koşulları, tablodaki sırayla."""

    READY = "ready"  # durum Teslime hazır
    NO_PROPOSED = "no_proposed"  # önerildi durumunda kalem yok
    KM_OUT = "km_out"  # çıkış km ≥ giriş km
    RECEIVER = "receiver"  # teslim alanın adı, beyanı ve imzası


MISSING_TEXT = {
    ChecklistItem.READY: "iş emri Teslime hazır durumunda değil",
    ChecklistItem.NO_PROPOSED: "karar bekleyen önerilen kalem var",
    ChecklistItem.KM_OUT: "çıkış km'si girilmedi ya da giriş km'sinden küçük",
    ChecklistItem.RECEIVER: "teslim alanın adı, beyanı ve imzası alınmadı",
}


class ClosingIncomplete(ValidationError):
    """KT-3'te eksik madde var; `missing` eksikleri tablo sırasıyla taşır."""

    def __init__(self, missing: tuple[ChecklistItem, ...]) -> None:
        texts = ", ".join(MISSING_TEXT[item] for item in missing)
        super().__init__(f"Kapanış kontrolü tamamlanmadı: {texts}.")
        self.missing = missing


# --- Veri şekilleri -----------------------------------------------------------


@dataclass(frozen=True)
class Handover:
    """Kapanış formu: çıkış km'si, teslim alan, beyan, imza (istemcinin PNG'si)
    ve isteğe bağlı sonraki bakım (BR-26)."""

    km_out: int | None
    received_by_name: str | None
    declaration_accepted: bool
    signature: bytes | None
    next_service_km: int | None = None
    next_service_date: date | None = None


@dataclass(frozen=True)
class Slip:
    """Kayıtlı servis fişi; toplamlar kapanış anının kopyasıdır."""

    id: int
    km_out: int
    received_by_name: str
    delivered_at: datetime
    delivered_by_name: str
    totals: money.Amounts
    next_service_km: int | None
    next_service_date: date | None


@dataclass(frozen=True)
class DeliveryView:
    """Kapanış ekranı (S6): kontrol bilgisi, fişin kalemleri ve toplamı.

    Teslimden önce fiş onaylı kalemlerden önizlenir; teslimden sonra `slip`
    kayıtlı fiştir ve kalemler değişmez (BR-14).
    """

    work_order: WorkOrder
    vehicle: Vehicle
    owner_name: str
    km_in: int
    proposed_count: int
    approved: list[LineView]
    deferred: list[LineView]
    totals: money.Amounts  # onaylı kalemlerin toplamı (BR-03)
    slip: Slip | None


# --- Kontrol listesi (KT-3) -----------------------------------------------------


def missing_items(
    status: Status,
    proposed_count: int,
    km_in: int,
    handover: Handover,
) -> tuple[ChecklistItem, ...]:
    """KT-3'ün eksik maddeleri, tablo sırasıyla; boşsa iş emri kapanır."""
    receiver = (
        bool(handover.received_by_name and handover.received_by_name.strip())
        and handover.declaration_accepted is True
        and bool(handover.signature)
    )
    done = {
        ChecklistItem.READY: status == Status.READY,
        ChecklistItem.NO_PROPOSED: proposed_count == 0,
        ChecklistItem.KM_OUT: handover.km_out is not None and handover.km_out >= km_in,
        ChecklistItem.RECEIVER: receiver,
    }
    return tuple(item for item in ChecklistItem if not done[item])


# --- Okuma --------------------------------------------------------------------


def _load(session: Session, work_order_id: int) -> WorkOrder:
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    return work_order


def _lines(session: Session, work_order_id: int) -> list[LineItem]:
    return list(
        session.scalars(
            select(LineItem)
            .where(LineItem.work_order_id == work_order_id)
            .order_by(LineItem.created_at, LineItem.id)
        )
    )


def _km_in(session: Session, work_order: WorkOrder) -> int:
    return session.get(Intake, work_order.intake_id).km_in


def _slip_row(session: Session, work_order_id: int) -> ServiceSlip | None:
    return session.scalar(
        select(ServiceSlip).where(ServiceSlip.work_order_id == work_order_id)
    )


def _slip(session: Session, row: ServiceSlip) -> Slip:
    return Slip(
        id=row.id,
        km_out=row.km_out,
        received_by_name=row.received_by_name,
        delivered_at=row.delivered_at,
        delivered_by_name=session.get(Staff, row.delivered_by_id).full_name,
        totals=money.Amounts(row.total_net_kurus, row.total_vat_kurus),
        next_service_km=row.next_service_km,
        next_service_date=row.next_service_date,
    )


def _with(lines: list[LineItem], status: ApprovalStatus) -> list[LineView]:
    return [
        LineView(line, line_amounts(line))
        for line in lines
        if line.approval_status == status
    ]


def delivery_view(
    session: Session, clock: Clock, actor: Actor, work_order_id: int
) -> DeliveryView:
    """Kapanış ekranının verisi; teslim edilmişse kayıtlı fişle (FR-14)."""
    require(actor, Action.CLOSE_WORK_ORDER)
    work_order = _load(session, work_order_id)
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    lines = _lines(session, work_order_id)
    row = _slip_row(session, work_order_id)
    return DeliveryView(
        work_order=work_order,
        vehicle=vehicle,
        owner_name=session.get(Customer, vehicle.customer_id).full_name,
        km_in=_km_in(session, work_order),
        proposed_count=len(_with(lines, ApprovalStatus.PROPOSED)),
        approved=_with(lines, ApprovalStatus.APPROVED),
        deferred=_with(lines, ApprovalStatus.DEFERRED),
        totals=totals(lines).approved,
        slip=row and _slip(session, row),
    )


def slip_signature(session: Session, actor: Actor, work_order_id: int) -> bytes:
    """Servis fişindeki teslim alan imzası (FR-19); fiş yoksa bulunamadı."""
    require(actor, Action.CLOSE_WORK_ORDER)
    row = _slip_row(session, work_order_id)
    if row is None:
        raise NotFoundError(NO_SLIP)
    return session.get(Signature, row.signature_id).data


# --- Kapanış (FR-14, BR-14) -----------------------------------------------------


def _check_km(km_out: int | None) -> None:
    if km_out is not None and not 0 <= km_out <= MAX_KM:
        raise ValidationError(KM_OUT_INVALID, field="km_out")


def _check_next_service(handover: Handover, today: date) -> None:
    """Sonraki bakım (BR-26): km çıkış km'sinden büyük, tarih teslim gününden
    sonra. Teslim günü İstanbul günüdür (BR-15)."""
    next_km = handover.next_service_km
    if next_km is not None and not handover.km_out < next_km <= MAX_KM:
        raise ValidationError(NEXT_KM_INVALID, field="next_service_km")
    next_date = handover.next_service_date
    if next_date is not None and next_date <= today:
        raise ValidationError(NEXT_DATE_INVALID, field="next_service_date")


def _proposed_count(session: Session, work_order_id: int) -> int:
    return session.scalar(
        select(func.count()).where(
            LineItem.work_order_id == work_order_id,
            LineItem.approval_status == ApprovalStatus.PROPOSED,
        )
    )


def _signature(name: str, png: bytes, now: datetime) -> Signature:
    return Signature(
        signer_name=name,
        signer_role=SignerRole.RECEIVED_BY,
        data=png,
        size_bytes=len(png),
        sha256=hashlib.sha256(png).hexdigest(),
        signed_at=now,
    )


def close_work_order(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    handover: Handover,
) -> ServiceSlip:
    """İş emrini kapatır ve servis fişini üretir (UC-07 4–5, FR-14).

    Sıra: alan biçimi, KT-3, sonraki bakım, imzanın temizlenmesi; hepsi
    geçerse geçiş, imza, fiş ve km okuması aynı işlemde yazılır. Teslim
    edilmiş iş emri ikinci kez kapanmaz (ConflictError).
    """
    require(actor, Action.CLOSE_WORK_ORDER)
    work_order = _load(session, work_order_id)
    if work_order.status == Status.DELIVERED:
        raise ConflictError(ALREADY_DELIVERED)
    _check_km(handover.km_out)
    missing = missing_items(
        Status(work_order.status),
        _proposed_count(session, work_order_id),
        _km_in(session, work_order),
        handover,
    )
    if missing:
        raise ClosingIncomplete(missing)
    name = _received_by(handover.received_by_name)
    now = clock.now()
    _check_next_service(handover, now.astimezone(ISTANBUL).date())
    png = sanitize_signature(handover.signature)
    transition(session, clock, SYSTEM, work_order_id, Status.DELIVERED)
    return _write_slip(session, actor, work_order, handover, name, png, now)


def _received_by(raw: str | None) -> str:
    try:
        return clean_text(raw, 1, NAME_MAX, NAME_INVALID, collapse=True)
    except ValidationError as exc:
        raise ValidationError(str(exc), field="received_by_name") from exc


def _write_slip(
    session: Session,
    actor: Actor,
    work_order: WorkOrder,
    handover: Handover,
    name: str,
    png: bytes,
    now: datetime,
) -> ServiceSlip:
    """İmza, fiş ve çıkış km okuması; çağıranın işlemindedir."""
    signature = _signature(name, png, now)
    session.add(signature)
    session.flush()
    approved = totals(_lines(session, work_order.id)).approved
    slip = ServiceSlip(
        work_order_id=work_order.id,
        signature_id=signature.id,
        delivered_by_id=actor.staff_id,
        km_out=handover.km_out,
        received_by_name=name,
        declaration_accepted=True,
        total_net_kurus=approved.net_kurus,
        total_vat_kurus=approved.vat_kurus,
        total_kurus=approved.total_kurus,
        next_service_km=handover.next_service_km,
        next_service_date=handover.next_service_date,
        delivered_at=now,
    )
    session.add_all(
        [
            slip,
            OdometerReading(
                vehicle_id=work_order.vehicle_id,
                work_order_id=work_order.id,
                km=handover.km_out,
                source=OdometerSource.DELIVERY,
                read_at=now,
            ),
        ]
    )
    session.flush()
    return slip
