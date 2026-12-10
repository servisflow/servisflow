"""Randevu takvimi (UC-08, FR-16, BR-15, BR-16, BR-19).

Randevu kayıtlı bir araç için alınır ve 30 dakikalık bir dilimi kaplar.
Başlangıç İstanbul saatiyle :00 ya da :30'dur ve geçmişte olamaz; saat dilimi
verilmeyen zaman İstanbul saatidir (BR-15). Bir dilimde birden çok randevu
olabilir; aynı araç için aynı günde ikinci bekleyen randevu reddedilir
(Figma S11 Durumlar). Saklanan durumlar Bekleniyor, Geldi ve Gelmedi'dir;
"Gecikti" başlangıcı geçmiş Bekleniyor randevudan hesaplanır.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session

from servisflow.repository.codes import AppointmentStatus, CustomerKind
from servisflow.repository.models import (
    Appointment,
    Customer,
    Intake,
    ShopSettings,
    Staff,
    Vehicle,
    WorkOrder,
)
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import (
    ConflictError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from servisflow.services.intake import (
    ALREADY_LINKED,
    VEHICLE_NOT_FOUND,
    appointment_linked,
    open_work_order,
)
from servisflow.services.text import clean_text
from servisflow.services.vehicles import format_plate, mask_phone

SLOT = timedelta(minutes=30)
MAX_DAYS = 7
NOTE_MAX = 500
NOT_FOUND = "Randevu bulunamadı."
SLOT_INVALID = "Randevu :00 ya da :30'da başlar (ör. 10:00, 10:30)."
PAST = "Geçmiş bir saate randevu verilemez."
RANGE = "Randevu zamanı geçerli bir tarih olmalıdır."
NOTE_INVALID = f"Talep en çok {NOTE_MAX} karakter olabilir."
SAME_DAY = (
    "Bu araç için o gün randevu var: {plate} için {when} randevusu kayıtlı."
    " Saati değiştirin ya da mevcut randevuyu açın."
)
NOT_EXPECTED = "Yalnız Bekleniyor durumundaki randevu değiştirilir ya da silinir."
NO_SHOW_EARLY = "Randevu başlangıç saatinden önce Gelmedi yapılamaz."
OPEN_ORDER = (
    "Bu aracın açık iş emri var ({number}). Kabul başlatılamaz; önce açık iş"
    " emrini teslim edin ya da iptal edin."
)
DAYS_INVALID = f"Gün sayısı 1 ile {MAX_DAYS} arasında olmalıdır."
SHOP_FALLBACK = "Servisimiz"


@dataclass(frozen=True)
class AppointmentView:
    """Takvimdeki randevu (S11). Telefon maskelidir; WhatsApp bağlantısı
    numarayı taşır, çünkü mesajı danışman gönderir (K2)."""

    id: int
    vehicle_id: int
    plate: str
    plate_foreign: bool
    vehicle: str
    customer_name: str
    phone_masked: str
    starts_at: datetime
    note: str | None
    status: AppointmentStatus
    late: bool
    created_by_name: str
    created_at: datetime
    work_order_id: int | None
    work_order_number: str | None
    message: str
    whatsapp_url: str


# --- Zaman ---------------------------------------------------------------------


def _starts_at(clock: Clock, value: datetime) -> datetime:
    """İstanbul saatiyle :00 ya da :30, saniyesiz; geçmişte değil (BR-19)."""
    local = value if value.tzinfo else value.replace(tzinfo=ISTANBUL)
    try:
        utc = local.astimezone(timezone.utc)
    except OverflowError as exc:
        raise ValidationError(RANGE, field="starts_at") from exc
    local = utc.astimezone(ISTANBUL)
    if local.minute not in (0, 30) or local.second or local.microsecond:
        raise ValidationError(SLOT_INVALID, field="starts_at")
    if utc < clock.now():
        raise ValidationError(PAST, field="starts_at")
    return utc


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    """İstanbul gününün UTC başı ve sonu."""
    start = datetime.combine(day, time(), tzinfo=ISTANBUL)
    end = datetime.combine(day + timedelta(days=1), time(), tzinfo=ISTANBUL)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def _when(moment: datetime) -> str:
    return f"{moment.astimezone(ISTANBUL):%d.%m.%Y %H:%M}"


def _note(note: str | None) -> str | None:
    if note is None or note == "" or note.isspace():
        return None
    try:
        return clean_text(note, 1, NOTE_MAX, NOTE_INVALID, multiline=True)
    except ValidationError as error:
        raise ValidationError(str(error), field="note") from None


# --- Okuma ---------------------------------------------------------------------


def _load(session: Session, appointment_id: int) -> Appointment:
    appointment = session.get(Appointment, appointment_id)
    if appointment is None:
        raise NotFoundError(NOT_FOUND)
    return appointment


def _message(
    session: Session, appointment: Appointment, vehicle: Vehicle, customer: Customer
) -> tuple[str, str]:
    """Müşteriye gidecek hazır metin ve WhatsApp bağlantısı (FR-16, K2)."""
    settings = session.get(ShopSettings, 1)
    shop = settings.name if settings else SHOP_FALLBACK
    plate = format_plate(vehicle.plate_normalized, vehicle.plate_foreign)
    # Kişiye adıyla, şirkete unvanıyla hitap edilir.
    name = (
        customer.full_name
        if customer.kind == CustomerKind.COMPANY
        else customer.full_name.split()[0]
    )
    message = (
        f"Merhaba {name}, {shop} randevunuz {_when(appointment.starts_at)} için"
        f" alındı. Plaka: {plate}. Değişiklik için bizi arayabilirsiniz."
    )
    return message, f"https://wa.me/90{customer.phone}?text={quote(message)}"


def _view(session: Session, clock: Clock, appointment: Appointment) -> AppointmentView:
    vehicle = session.get(Vehicle, appointment.vehicle_id)
    customer = session.get(Customer, vehicle.customer_id)
    work_order = session.scalar(
        select(WorkOrder)
        .join(Intake, WorkOrder.intake_id == Intake.id)
        .where(Intake.appointment_id == appointment.id)
    )
    status = AppointmentStatus(appointment.visit_status)
    message, whatsapp_url = _message(session, appointment, vehicle, customer)
    return AppointmentView(
        id=appointment.id,
        vehicle_id=vehicle.id,
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        vehicle=" ".join(
            str(part)
            for part in (vehicle.brand, vehicle.model, vehicle.model_year)
            if part
        ),
        customer_name=customer.full_name,
        phone_masked=mask_phone(customer.phone),
        starts_at=appointment.starts_at,
        note=appointment.note,
        status=status,
        late=status == AppointmentStatus.EXPECTED
        and clock.now() > appointment.starts_at,
        created_by_name=session.get(Staff, appointment.created_by_id).full_name,
        created_at=appointment.created_at,
        work_order_id=work_order and work_order.id,
        work_order_number=work_order and work_order.number,
        message=message,
        whatsapp_url=whatsapp_url,
    )


def calendar(
    session: Session, clock: Clock, actor: Actor, start_day: date, days: int
) -> list[AppointmentView]:
    """Gün ya da hafta görünümü (S11): başlangıç gününden `days` İstanbul günü."""
    require(actor, Action.MANAGE_APPOINTMENTS)
    if not 1 <= days <= MAX_DAYS:
        raise ValidationError(DAYS_INVALID, field="days")
    start, _ = _day_bounds(start_day)
    _, end = _day_bounds(start_day + timedelta(days=days - 1))
    rows = session.scalars(
        select(Appointment)
        .where(Appointment.starts_at >= start, Appointment.starts_at < end)
        .order_by(Appointment.starts_at, Appointment.id)
    )
    return [_view(session, clock, row) for row in rows]


def appointment_view(
    session: Session, clock: Clock, actor: Actor, appointment_id: int
) -> AppointmentView:
    require(actor, Action.MANAGE_APPOINTMENTS)
    return _view(session, clock, _load(session, appointment_id))


# --- Yazma ---------------------------------------------------------------------


def _reject_same_day(
    session: Session, vehicle_id: int, starts_at: datetime, own_id: int | None
) -> None:
    """Aynı araç için aynı İstanbul gününde bekleyen ikinci randevu olmaz."""
    start, end = _day_bounds(starts_at.astimezone(ISTANBUL).date())
    other = session.scalar(
        select(Appointment).where(
            Appointment.vehicle_id == vehicle_id,
            Appointment.visit_status == AppointmentStatus.EXPECTED,
            Appointment.starts_at >= start,
            Appointment.starts_at < end,
            Appointment.id != (own_id or 0),
        )
    )
    if other is not None:
        vehicle = session.get(Vehicle, vehicle_id)
        raise DuplicateError(
            SAME_DAY.format(
                plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
                when=_when(other.starts_at),
            ),
            field="starts_at",
            existing_id=other.id,
        )


def create_appointment(
    session: Session,
    clock: Clock,
    actor: Actor,
    vehicle_id: int,
    starts_at: datetime,
    note: str | None,
) -> Appointment:
    """Yeni randevu Bekleniyor durumunda (UC-08 2–3)."""
    require(actor, Action.MANAGE_APPOINTMENTS)
    if session.get(Vehicle, vehicle_id) is None:
        raise ValidationError(VEHICLE_NOT_FOUND, field="vehicle_id")
    start = _starts_at(clock, starts_at)
    text = _note(note)
    _reject_same_day(session, vehicle_id, start, None)
    appointment = Appointment(
        vehicle_id=vehicle_id,
        starts_at=start,
        note=text,
        visit_status=AppointmentStatus.EXPECTED,
        created_by_id=actor.staff_id,
        created_at=clock.now(),
    )
    session.add(appointment)
    session.flush()
    return appointment


def _expected(session: Session, appointment_id: int) -> Appointment:
    appointment = _load(session, appointment_id)
    if appointment.visit_status != AppointmentStatus.EXPECTED:
        raise ConflictError(NOT_EXPECTED)
    return appointment


def update_appointment(
    session: Session,
    clock: Clock,
    actor: Actor,
    appointment_id: int,
    starts_at: datetime,
    note: str | None,
) -> Appointment:
    """Başlamamış randevunun saati ve talebi değişir (UC-08 2c)."""
    require(actor, Action.MANAGE_APPOINTMENTS)
    appointment = _expected(session, appointment_id)
    start = _starts_at(clock, starts_at)
    text = _note(note)
    _reject_same_day(session, appointment.vehicle_id, start, appointment.id)
    appointment.starts_at, appointment.note = start, text
    session.flush()
    return appointment


def delete_appointment(session: Session, actor: Actor, appointment_id: int) -> None:
    """Başlamamış randevu silinir (BR-16, UC-08 2c)."""
    require(actor, Action.MANAGE_APPOINTMENTS)
    session.delete(_expected(session, appointment_id))
    session.flush()


def mark_no_show(
    session: Session, clock: Clock, actor: Actor, appointment_id: int
) -> Appointment:
    """Gelmedi: yalnız başlangıç saatinden sonra (BR-19, UC-08 4b)."""
    require(actor, Action.MANAGE_APPOINTMENTS)
    appointment = _expected(session, appointment_id)
    if clock.now() <= appointment.starts_at:
        raise ConflictError(NO_SHOW_EARLY)
    appointment.visit_status = AppointmentStatus.NO_SHOW
    session.flush()
    return appointment


def _reject_open(session: Session, vehicle_id: int) -> None:
    current = open_work_order(session, vehicle_id)
    if current is not None:
        raise DuplicateError(
            OPEN_ORDER.format(number=current.number),
            field="vehicle_id",
            existing_id=current.id,
        )


def arrive(
    session: Session, clock: Clock, actor: Actor, appointment_id: int
) -> Appointment:
    """ "Geldi · Kabul başlat": randevu Geldi olur; ön yüz kabul formunu
    randevuya bağlı açar (UC-08 4–5). Açık iş emri varsa reddedilir (4c).
    Geldi'de bırakılmış ve kabule bağlanmamış randevu yeniden açılabilir."""
    require(actor, Action.CREATE_INTAKE)
    appointment = _load(session, appointment_id)
    if appointment.visit_status == AppointmentStatus.NO_SHOW:
        raise ConflictError(NOT_EXPECTED)
    if appointment_linked(session, appointment.id):
        raise ConflictError(ALREADY_LINKED)
    _reject_open(session, appointment.vehicle_id)
    appointment.visit_status = AppointmentStatus.ARRIVED
    session.flush()
    return appointment
