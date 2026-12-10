"""Dijital araç kabulü (UC-03; FR-05, BR-08, BR-15, BR-16; ADR-010, ADR-012).

Kabul belgesi, fotoğrafları, giriş km okuması ve **Açık** iş emri tek
veritabanı işleminde yazılır; biri yazılamazsa hiçbiri kalmaz. Teslim zamanını
sistem atar (BR-15). Kaydedilen kabul değişmez: bu modülde güncelleme
fonksiyonu yoktur ve API'de kabulü değiştiren yol yoktur (BR-08, BR-16).
Bir aracın en fazla bir açık iş emri olur; veritabanındaki kısmi tekil dizin
eş zamanlı iki kabulü de durdurur.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from servisflow.repository.codes import (
    AppointmentStatus,
    OdometerSource,
    PhotoAngle,
    PromiseDefault,
    Status,
)
from servisflow.repository.models import (
    CLOSED_STATUSES,
    MAX_KM,
    Appointment,
    Customer,
    Intake,
    OdometerReading,
    Photo,
    ShopSettings,
    Staff,
    StatusChange,
    Vehicle,
    WorkOrder,
)
from servisflow.services.access import Action, Actor, require, require_assigned
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import (
    ConflictError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from servisflow.services.photos import sanitize_image
from servisflow.services.text import clean_text

REQUIRED_ANGLES = (PhotoAngle.FRONT, PhotoAngle.REAR, PhotoAngle.LEFT, PhotoAngle.RIGHT)
INTAKE_ANGLES = (*REQUIRED_ANGLES, PhotoAngle.DAMAGE)
ANGLE_LABELS = {
    PhotoAngle.FRONT: "ön",
    PhotoAngle.REAR: "arka",
    PhotoAngle.LEFT: "sol",
    PhotoAngle.RIGHT: "sağ",
    PhotoAngle.DAMAGE: "hasar",
}
MAX_DAMAGE_PHOTOS = 4
# Kabulün en çok fotoğrafı: her zorunlu açıdan 1 ve hasar fotoğrafları (YN-05).
MAX_PHOTOS = len(REQUIRED_ANGLES) + MAX_DAMAGE_PHOTOS
COMPLAINT_MAX = 1000
NAME_MAX = 100
KM_REASON_MAX = 200

VEHICLE_NOT_FOUND = "Araç bulunamadı."
WRONG_APPOINTMENT = "Randevu bu araca ait değil ya da bulunamadı."
ALREADY_LINKED = "Bu randevu zaten bir kabule bağlı ya da Gelmedi olarak işaretli."
WORK_ORDER_NOT_FOUND = "İş emri bulunamadı."
OPEN_WORK_ORDER = (
    "Bu aracın açık iş emri var ({number}). Açık iş emri teslim edilmeden ya da"
    " iptal edilmeden yeni kabul başlatılamaz."
)
KM_INVALID = "Giriş km'si 0–2.000.000 arasında bir tam sayı olmalıdır."
KM_REASON_REQUIRED = (
    "Giriş km'si son okumadan ({last} km) düşük. Gerekçeyi yazın"
    f" (en fazla {KM_REASON_MAX} karakter), örneğin gösterge değişimi."
)
COMPLAINT_INVALID = f"Şikâyet 1–{COMPLAINT_MAX} karakter olmalıdır."
HANDED_OVER_BY_INVALID = f"Teslim edenin adı 1–{NAME_MAX} karakter olmalıdır."
DECLARATION_REQUIRED = "Teslim eden kabul beyanını onaylamalıdır."
MISSING_ANGLES = "Zorunlu fotoğraflar eksik: {angles}."
DUPLICATE_ANGLE = "Ön, arka, sol ve sağ için birer fotoğraf yükleyin."
TOO_MANY_DAMAGE = f"En fazla {MAX_DAMAGE_PHOTOS} hasar fotoğrafı yüklenebilir."
UNKNOWN_ANGLE = "Kabulde yalnız ön, arka, sol, sağ ve hasar fotoğrafı yüklenir."


@dataclass(frozen=True)
class PhotoUpload:
    """Yüklenen ham dosya ve açısı; içerik kayıttan önce temizlenir (ADR-012).

    Akış, yetki ve açı sayısı denetiminden sonra okunur; reddedilen istekte
    dosyalar okunmaz.
    """

    angle: PhotoAngle
    data: bytes | BinaryIO


@dataclass(frozen=True)
class PhotoRef:
    id: int
    angle: PhotoAngle


@dataclass(frozen=True)
class IntakeRecord:
    """Kilitli kabul belgesi ve açtığı iş emri; salt okunur görünüm."""

    work_order: WorkOrder
    intake: Intake
    vehicle: Vehicle
    owner: Customer
    received_by: str
    photos: list[PhotoRef]


# --- Okuma yardımcıları (araç kartı da kullanır) ------------------------------


def last_reading(session: Session, vehicle_id: int) -> OdometerReading | None:
    """Aracın en son kaydedilen km okuması (kabul ya da teslim)."""
    return session.scalar(
        select(OdometerReading)
        .where(OdometerReading.vehicle_id == vehicle_id)
        .order_by(OdometerReading.read_at.desc(), OdometerReading.id.desc())
        .limit(1)
    )


def open_work_order(session: Session, vehicle_id: int) -> WorkOrder | None:
    """Aracın teslim edilmemiş ve iptal edilmemiş iş emri; en fazla bir tane."""
    return session.scalar(
        select(WorkOrder).where(
            WorkOrder.vehicle_id == vehicle_id,
            WorkOrder.status.not_in(CLOSED_STATUSES),
        )
    )


# --- Doğrulama ---------------------------------------------------------------


def _for_field(field: str, parse, *args, **kwargs):
    """Hatayı isteğin alanına bağlar; ön yüz mesajı o alanın altında gösterir."""
    try:
        return parse(*args, **kwargs)
    except ValidationError as exc:
        raise ValidationError(str(exc), field=field) from exc


def _reject_open(session: Session, vehicle_id: int) -> None:
    """Açık iş emri varsa reddeder; ön yüz var olan iş emrine bağlantı verir."""
    current = open_work_order(session, vehicle_id)
    if current is not None:
        raise DuplicateError(
            OPEN_WORK_ORDER.format(number=current.number),
            field="vehicle_id",
            existing_id=current.id,
        )


def appointment_linked(session: Session, appointment_id: int) -> bool:
    """Randevu bir kabule bağlı mı (FR-16: bir randevu tek kabule bağlanır)."""
    found = session.scalar(
        select(Intake.id).where(Intake.appointment_id == appointment_id)
    )
    return found is not None


def _appointment(session: Session, appointment_id: int, vehicle_id: int) -> int:
    """Kabulün randevu bağı (FR-05): aracın, bağlanmamış ve Gelmedi olmayan
    randevusu; randevu Geldi olur (BR-19)."""
    appointment = session.get(Appointment, appointment_id)
    if appointment is None or appointment.vehicle_id != vehicle_id:
        raise ValidationError(WRONG_APPOINTMENT, field="appointment_id")
    if appointment.visit_status == AppointmentStatus.NO_SHOW or appointment_linked(
        session, appointment_id
    ):
        raise ConflictError(ALREADY_LINKED)
    appointment.visit_status = AppointmentStatus.ARRIVED
    return appointment.id


def _km_reason(
    session: Session, vehicle_id: int, km_in: int | None, km_reason: str | None
) -> str | None:
    """Km 0–2.000.000; son okumadan düşükse gerekçe zorunludur (BR-08).

    Gerekçe yalnız km düşükken saklanır; değilse anlamı yoktur.
    """
    if km_in is None or not 0 <= km_in <= MAX_KM:
        raise ValidationError(KM_INVALID, field="km_in")
    last = last_reading(session, vehicle_id)
    if last is None or km_in >= last.km:
        return None
    message = KM_REASON_REQUIRED.format(last=f"{last.km:,}".replace(",", "."))
    return _for_field(
        "km_reason", clean_text, km_reason, 1, KM_REASON_MAX, message, collapse=True
    )


def _check_angles(photos: list[PhotoUpload]) -> None:
    """Dört zorunlu açı birer kez; hasar isteğe bağlı ve sınırlı (BR-08)."""
    counts = Counter(photo.angle for photo in photos)
    if any(angle not in INTAKE_ANGLES for angle in counts):
        raise ValidationError(UNKNOWN_ANGLE, field="photos")
    missing = [ANGLE_LABELS[angle] for angle in REQUIRED_ANGLES if not counts[angle]]
    if missing:
        angles = ", ".join(missing)
        raise ValidationError(MISSING_ANGLES.format(angles=angles), field="photos")
    if any(counts[angle] > 1 for angle in REQUIRED_ANGLES):
        raise ValidationError(DUPLICATE_ANGLE, field="photos")
    if counts[PhotoAngle.DAMAGE] > MAX_DAMAGE_PHOTOS:
        raise ValidationError(TOO_MANY_DAMAGE, field="photos.damage")


def _clean_photos(photos: list[PhotoUpload]) -> list[PhotoUpload]:
    """Türü içerikten denetler, küçültür, meta veriyi atar (ADR-012, NFR-12)."""
    return [
        PhotoUpload(
            photo.angle,
            _for_field(f"photos.{photo.angle}", sanitize_image, photo.data),
        )
        for photo in photos
    ]


def next_work_order_number(session: Session, now: datetime) -> str:
    """Yıl ve yıl içindeki sıra: `2026-0001`. İş emri silinmediği için sayı
    sırayı verir (BR-16). Kabul satırı yazıldıktan sonra çağrılır; SQLite yazma
    kilidi o andan sonra bu işlemdedir, iki kabul aynı numarayı alamaz."""
    year = now.astimezone(ISTANBUL).year
    taken = session.scalar(
        select(func.count()).where(WorkOrder.number.startswith(f"{year}-"))
    )
    return f"{year}-{taken + 1:04d}"


# Teslim sözü varsayılanı: (gün farkı, saat) İstanbul saatiyle (BR-28).
_PROMISES = {
    PromiseDefault.SAME_DAY_18: (0, time(18)),
    PromiseDefault.NEXT_DAY_12: (1, time(12)),
    PromiseDefault.NEXT_DAY_18: (1, time(18)),
}


def default_promise(session: Session, now: datetime) -> datetime | None:
    """Ayardaki teslim sözü varsayılanından söz verilen zaman (BR-28).

    Hesaplanan zaman kabul anından önce ya da ona eşitse bir gün sonrası
    alınır. Ayar yoksa ya da "Yok" seçildiyse söz boş kalır."""
    settings = session.get(ShopSettings, 1)
    rule = None if settings is None else _PROMISES.get(settings.promise_default)
    if rule is None:
        return None
    days, at = rule
    local = now.astimezone(ISTANBUL)
    promised = datetime.combine(local.date() + timedelta(days=days), at, ISTANBUL)
    return promised if promised > local else promised + timedelta(days=1)


# --- Kabul (FR-05) -----------------------------------------------------------


def _write(
    session: Session,
    intake: Intake,
    photos: list[PhotoUpload],
    actor: Actor,
    km_reason: str | None,
) -> WorkOrder:
    """Kabul, iş emri, fotoğraflar, km okuması ve geçmişin ilk satırı."""
    now = intake.handed_over_at
    session.add(intake)
    session.flush()
    # İlk yazmayla SQLite yazma kilidi bu işleme geçti. Km denetimi, fotoğraflar
    # temizlenirken araya giren kabulün okumasını da görerek yinelenir (BR-08).
    intake.km_reason = _km_reason(session, intake.vehicle_id, intake.km_in, km_reason)
    work_order = WorkOrder(
        number=next_work_order_number(session, now),
        intake_id=intake.id,
        vehicle_id=intake.vehicle_id,
        advisor_id=actor.staff_id,
        opened_at=now,
        promised_at=default_promise(session, now),
    )
    session.add(work_order)
    session.flush()
    session.add_all(
        Photo(
            intake_id=intake.id,
            angle=photo.angle,
            data=photo.data,
            size_bytes=len(photo.data),
            created_at=now,
        )
        for photo in photos
    )
    session.add(
        OdometerReading(
            vehicle_id=intake.vehicle_id,
            work_order_id=work_order.id,
            km=intake.km_in,
            source=OdometerSource.INTAKE,
            read_at=now,
        )
    )
    # İş emri Açık doğar; geçmişin ilk satırı açılışı ve açanı kaydeder (FR-07).
    session.add(
        StatusChange(
            work_order_id=work_order.id,
            from_status=None,
            to_status=Status.OPEN,
            staff_id=actor.staff_id,
            changed_at=now,
        )
    )
    session.flush()
    return work_order


def create_intake(
    session: Session,
    clock: Clock,
    actor: Actor,
    vehicle_id: int,
    km_in: int | None,
    complaint: str,
    photos: list[PhotoUpload],
    handed_over_by: str,
    declaration_accepted: bool,
    km_reason: str | None = None,
    appointment_id: int | None = None,
) -> WorkOrder:
    """Kabul belgesini kilitli kaydeder ve iş emrini Açık durumunda açar (FR-05).

    Randevudan başlayan kabul randevuya bağlanır ve randevu Geldi olur.

    Alanlar formdaki sırayla denetlenir; ilk hatalı alan `field` ile döner.
    Açık iş emri varsa `DuplicateError` o iş emrinin kimliğini taşır.
    """
    require(actor, Action.CREATE_INTAKE)
    vehicle = session.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise NotFoundError(VEHICLE_NOT_FOUND)
    _reject_open(session, vehicle_id)
    reason = _km_reason(session, vehicle_id, km_in, km_reason)
    text = _for_field(
        "complaint", clean_text, complaint, 1, COMPLAINT_MAX, COMPLAINT_INVALID, True
    )
    _check_angles(photos)
    name = _for_field(
        "handed_over_by",
        clean_text,
        handed_over_by,
        1,
        NAME_MAX,
        HANDED_OVER_BY_INVALID,
        collapse=True,
    )
    if declaration_accepted is not True:
        raise ValidationError(DECLARATION_REQUIRED, field="declaration_accepted")
    if appointment_id is not None:
        appointment_id = _appointment(session, appointment_id, vehicle_id)
    intake = Intake(
        appointment_id=appointment_id,
        vehicle_id=vehicle_id,
        received_by_id=actor.staff_id,
        plate_snapshot=vehicle.plate_normalized,
        km_in=km_in,
        km_reason=reason,
        complaint=text,
        handed_over_by=name,
        declaration_accepted=True,
        handed_over_at=clock.now(),
    )
    clean = _clean_photos(photos)
    try:
        with session.begin_nested():
            return _write(session, intake, clean, actor, km_reason)
    except IntegrityError:
        _reject_open(session, vehicle_id)
        raise


# --- Kayıtlı kabulü gösterme --------------------------------------------------


def _photo_refs(session: Session, intake_id: int) -> list[PhotoRef]:
    order = {angle: i for i, angle in enumerate(INTAKE_ANGLES)}
    rows = session.execute(
        select(Photo.id, Photo.angle).where(Photo.intake_id == intake_id)
    )
    refs = [PhotoRef(id=pid, angle=PhotoAngle(angle)) for pid, angle in rows]
    return sorted(refs, key=lambda ref: (order[ref.angle], ref.id))


def intake_record(session: Session, actor: Actor, work_order_id: int) -> IntakeRecord:
    """İş emrinin kabul belgesi, fotoğraf kimlikleri ve iş emri başlığı.

    Teknisyen yalnız kendisine atanmış iş emrininkini görür (FR-09).
    """
    require(actor, Action.VIEW_WORK_ORDER)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(WORK_ORDER_NOT_FOUND)
    require_assigned(actor, work_order.technician_id)
    intake = session.get(Intake, work_order.intake_id)
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    return IntakeRecord(
        work_order=work_order,
        intake=intake,
        vehicle=vehicle,
        owner=session.get(Customer, vehicle.customer_id),
        received_by=session.get(Staff, intake.received_by_id).full_name,
        photos=_photo_refs(session, intake.id),
    )
