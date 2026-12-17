"""v2 veri modeli (veri-semasi.md, ADR-012, ADR-014, ADR-021).

Kayıtlar silinmez (BR-16), bu yüzden ilişkilerde silme zinciri yoktur.
Asıl denetim servis katmanındadır; buradaki CHECK kısıtları son savunma
hattıdır ve veri şemasındaki "Kısıtlar" tablosunun satırlarıdır. SQLite
sütun türünü ve `String(n)` uzunluğunu dayatmaz; tür ve sınırlar bu yüzden
açık CHECK kısıtıyla yazılır. Kod değerlerinin listesi `codes.py`'den gelir.
"""

from collections.abc import Iterable
from datetime import date, datetime, timezone

from sqlalchemy import (
    DDL,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    String,
    TypeDecorator,
    UniqueConstraint,
    event,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .codes import (
    AppointmentStatus,
    VAT_RATES,
    ApprovalChannel,
    ApprovalStatus,
    CustomerKind,
    FindingColor,
    LineKind,
    OdometerSource,
    PaymentMethod,
    PhotoAngle,
    PromiseDefault,
    Role,
    SignerRole,
    Status,
    SyncKind,
    SyncReason,
    SyncResult,
)
from .db import Base

MAX_KM = 2_000_000  # BR-08
PHOTO_MAX_BYTES = 10 * 1024 * 1024  # YN-05
SIGNATURE_MAX_BYTES = 200 * 1024  # ADR-021
MIN_PRICE_KURUS = 100  # 1 TL, tam TL (BR-02)
MAX_PRICE_KURUS = 100_000_000  # 1.000.000 TL (BR-02)
MAX_QUANTITY_X100 = 100_000  # 1.000 birim (BR-02)
MAX_HOURS_X100 = 10_000  # 100 saat işçilik (BR-02)
# Model yılı için gereksinimde sınır yok; servis üst sınırı saatten (gelecek yıl)
# alır, veritabanı yalnız açıkça yanlış değerleri reddeder.
MIN_MODEL_YEAR = 1900
MAX_MODEL_YEAR = 2100
CLOSED_STATUSES = (Status.DELIVERED, Status.CANCELLED)


def _in(column: str, values: Iterable[object]) -> str:
    literals = ", ".join(f"'{v}'" if isinstance(v, str) else str(v) for v in values)
    return f"{column} IN ({literals})"


def _length(column: str, low: int, high: int) -> str:
    """Alt sınır boşluksuz metne, üst sınır saklanan metnin tamamına uygulanır."""
    return f"length(trim({column})) >= {low} AND length({column}) <= {high}"


def _whole_kurus(column: str) -> str:
    return (
        f"typeof({column}) = 'integer'"
        f" AND {column} BETWEEN {MIN_PRICE_KURUS} AND {MAX_PRICE_KURUS}"
        f" AND {column} % 100 = 0"
    )


class UTCDateTime(TypeDecorator):
    """SQLite saat dilimi tutmaz: UTC'ye çevirip yazar, okurken UTC olarak işaretler."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Saat dilimi bilgisi olmayan zaman kaydedilemez")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        return None if value is None else value.replace(tzinfo=timezone.utc)


class Staff(Base):
    __tablename__ = "staff"
    __table_args__ = (
        CheckConstraint(_in("role", Role), name="ck_staff_role"),
        CheckConstraint(_length("username", 3, 50), name="ck_staff_username"),
        CheckConstraint(_length("full_name", 1, 100), name="ck_staff_full_name"),
        # Uzmanlık yalnız teknisyende vardır (FR-02).
        CheckConstraint(
            f"specialty IS NULL OR (role = '{Role.TECHNICIAN}'"
            f" AND {_length('specialty', 1, 50)})",
            name="ck_staff_specialty",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(default=True)
    must_change_password: Mapped[bool] = mapped_column(default=False)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    specialty: Mapped[str | None] = mapped_column(String(50))


class StaffSession(Base):
    """Personel oturumu; anahtarın kendisi değil SHA-256 özeti saklanır (ADR-016)."""

    __tablename__ = "staff_session"
    __table_args__ = (
        CheckConstraint("length(token_hash) = 64", name="ck_session_token_hash"),
        CheckConstraint("expires_at > created_at", name="ck_session_expiry"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_token: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class Customer(Base):
    """Araç sahibi. TCKN ve VKN tutulmaz (BR-07, K6)."""

    __tablename__ = "customer"
    __table_args__ = (
        CheckConstraint(
            "length(phone) = 10 AND phone GLOB '5*' AND phone NOT GLOB '*[^0-9]*'",
            name="ck_customer_phone",
        ),
        CheckConstraint(_in("kind", CustomerKind), name="ck_customer_kind"),
        CheckConstraint(_length("full_name", 1, 100), name="ck_customer_full_name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(10))
    contact_consent: Mapped[bool]
    # İzinlerin son değişme zamanı; eski değerler `consent_change`'tedir (UC-11 4a).
    contact_consent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    campaign_consent: Mapped[bool] = mapped_column(default=False)
    campaign_consent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ConsentChange(Base):
    """Müşteri izninin değişim geçmişi (UC-11 4a): yeni değer ve zamanı."""

    __tablename__ = "consent_change"
    __table_args__ = (
        CheckConstraint("kind IN ('contact', 'campaign')", name="ck_consent_kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"))
    kind: Mapped[str] = mapped_column(String(10))
    value: Mapped[bool]
    changed_by_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))
    changed_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Vehicle(Base):
    __tablename__ = "vehicle"
    __table_args__ = (
        CheckConstraint(
            "length(plate_normalized) BETWEEN 2 AND 12"
            " AND plate_normalized NOT GLOB '*[^0-9A-Z]*'",
            name="ck_vehicle_plate",
        ),
        CheckConstraint(
            "vin IS NULL OR (length(vin) = 17"
            " AND vin NOT GLOB '*[^0-9A-HJ-NPR-Z]*')",
            name="ck_vehicle_vin",
        ),
        CheckConstraint(_length("brand", 1, 50), name="ck_vehicle_brand"),
        CheckConstraint(_length("model", 1, 50), name="ck_vehicle_model"),
        CheckConstraint(
            f"color IS NULL OR ({_length('color', 1, 30)})", name="ck_vehicle_color"
        ),
        CheckConstraint(
            "model_year IS NULL OR (typeof(model_year) = 'integer'"
            f" AND model_year BETWEEN {MIN_MODEL_YEAR} AND {MAX_MODEL_YEAR})",
            name="ck_vehicle_model_year",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"))
    plate_normalized: Mapped[str] = mapped_column(String(12), unique=True)
    plate_foreign: Mapped[bool] = mapped_column(default=False)
    vin: Mapped[str | None] = mapped_column(String(17), unique=True)
    brand: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(50))
    model_year: Mapped[int | None]
    color: Mapped[str | None] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class OdometerReading(Base):
    __tablename__ = "odometer_reading"
    __table_args__ = (
        CheckConstraint(
            f"typeof(km) = 'integer' AND km BETWEEN 0 AND {MAX_KM}",
            name="ck_odometer_km",
        ),
        CheckConstraint(_in("source", OdometerSource), name="ck_odometer_source"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    work_order_id: Mapped[int | None] = mapped_column(ForeignKey("work_order.id"))
    km: Mapped[int]
    source: Mapped[str] = mapped_column(String(10))
    read_at: Mapped[datetime] = mapped_column(UTCDateTime)


class PlateRecord(Base):
    """Aracın eski plakası, başlangıç ve bitişiyle (FR-26, ADR-014). Güncel
    plaka araç kaydındadır; arama ve tekillik değişmez."""

    __tablename__ = "plate_record"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    plate_normalized: Mapped[str] = mapped_column(String(12))
    plate_foreign: Mapped[bool]
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ended_at: Mapped[datetime] = mapped_column(UTCDateTime)
    changed_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))


class Ownership(Base):
    """Aracın eski sahibi, başlangıç ve bitişiyle (FR-26, ADR-014)."""

    __tablename__ = "ownership"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"))
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ended_at: Mapped[datetime] = mapped_column(UTCDateTime)
    changed_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))


class Appointment(Base):
    """Randevu (BR-19, FR-16): kayıtlı araç, 30 dakikalık dilim.

    Başlangıcın İstanbul saatiyle :00 ya da :30 olduğunu ve geçmişte
    olmadığını servis denetler. Bir dilimde birden çok randevu olabilir.
    Kabul randevuya `intake.appointment_id` ile bağlanır.
    """

    __tablename__ = "appointment"
    __table_args__ = (
        CheckConstraint(
            _in("visit_status", AppointmentStatus), name="ck_appointment_status"
        ),
        CheckConstraint(
            f"note IS NULL OR ({_length('note', 1, 500)})", name="ck_appointment_note"
        ),
        Index("ix_appointment_starts_at", "starts_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime)
    note: Mapped[str | None] = mapped_column(String(500))
    visit_status: Mapped[str] = mapped_column(
        String(10), default=AppointmentStatus.EXPECTED
    )
    created_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Intake(Base):
    """Araç kabul belgesi; kaydedildikten sonra değişmez (BR-08)."""

    __tablename__ = "intake"
    __table_args__ = (
        CheckConstraint(
            f"typeof(km_in) = 'integer' AND km_in BETWEEN 0 AND {MAX_KM}",
            name="ck_intake_km",
        ),
        CheckConstraint("declaration_accepted = 1", name="ck_intake_declaration"),
        CheckConstraint(_length("complaint", 1, 1000), name="ck_intake_complaint"),
        CheckConstraint(
            _length("handed_over_by", 1, 100), name="ck_intake_handed_over_by"
        ),
        CheckConstraint(
            f"km_reason IS NULL OR ({_length('km_reason', 1, 200)})",
            name="ck_intake_km_reason",
        ),
        # İş emrinin aracı, kabulün aracıyla aynı olsun diye (work_order FK).
        UniqueConstraint("id", "vehicle_id", name="uq_intake_vehicle"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    received_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    plate_snapshot: Mapped[str] = mapped_column(String(12))
    km_in: Mapped[int]
    km_reason: Mapped[str | None] = mapped_column(String(200))
    complaint: Mapped[str] = mapped_column(String(1000))
    handed_over_by: Mapped[str] = mapped_column(String(100))
    declaration_accepted: Mapped[bool]
    handed_over_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # Randevudan başlayan kabul (FR-05, FR-16); bir randevu tek kabule bağlanır.
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointment.id"), unique=True
    )


class Photo(Base):
    """Temizlenmiş JPEG; ya kabule ya bulguya bağlıdır (ADR-012)."""

    __tablename__ = "photo"
    __table_args__ = (
        CheckConstraint(
            "(intake_id IS NULL) <> (finding_id IS NULL)", name="ck_photo_owner"
        ),
        CheckConstraint(
            f"size_bytes BETWEEN 1 AND {PHOTO_MAX_BYTES}", name="ck_photo_size"
        ),
        CheckConstraint(_in("angle", PhotoAngle), name="ck_photo_angle"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    intake_id: Mapped[int | None] = mapped_column(ForeignKey("intake.id"))
    finding_id: Mapped[int | None] = mapped_column(ForeignKey("finding.id"))
    angle: Mapped[str] = mapped_column(String(10))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    size_bytes: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class WorkOrder(Base):
    """İş emri. `status` yalnız `services.workflow.transition()` ile değişir (ADR-010).

    Varsayılan durum Açık'tır; böylece iş emrini açan kod da durumu yazmaz.
    `vehicle_id` kabulün aracıdır (bileşik yabancı anahtar ikisini eşit tutar).
    Kısmi tekil dizin, bir aracın aynı anda en fazla bir açık iş emri olmasını
    veritabanında da zorlar (BR-08); aynı araca eş zamanlı iki kabul de buna
    takılır.
    """

    __tablename__ = "work_order"
    __table_args__ = (
        ForeignKeyConstraint(
            ["intake_id", "vehicle_id"],
            ["intake.id", "intake.vehicle_id"],
            name="fk_work_order_intake_vehicle",
        ),
        Index(
            "uq_work_order_open_vehicle",
            "vehicle_id",
            unique=True,
            sqlite_where=text(f"NOT ({_in('status', CLOSED_STATUSES)})"),
        ),
        CheckConstraint(_in("status", Status), name="ck_work_order_status"),
        CheckConstraint(
            f"(closed_at IS NOT NULL) = ({_in('status', CLOSED_STATUSES)})",
            name="ck_work_order_closed_at",
        ),
        CheckConstraint(
            f"status <> '{Status.CANCELLED}'"
            " OR (cancel_reason IS NOT NULL AND length(trim(cancel_reason)) > 0)",
            name="ck_work_order_cancel_reason",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str] = mapped_column(String(20), unique=True)
    intake_id: Mapped[int] = mapped_column(ForeignKey("intake.id"), unique=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    advisor_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    technician_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))
    status: Mapped[str] = mapped_column(String(20), default=Status.OPEN)
    promised_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    opened_at: Mapped[datetime] = mapped_column(UTCDateTime)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    cancel_reason: Mapped[str | None] = mapped_column(String(200))
    # Teknisyen her değiştiğinde artar; çevrimdışı öğe gördüğü atamayı taşır
    # ve güncel atama değilse reddedilir (KT-5 sütun 2, ADR-019 Ç5).
    assignment_id: Mapped[int] = mapped_column(default=0)


class StatusChange(Base):
    """Durum geçiş geçmişi (FR-07). `staff_id` boşsa geçişi sistem yaptı."""

    __tablename__ = "status_change"
    __table_args__ = (
        CheckConstraint(
            f"from_status IS NULL OR {_in('from_status', Status)}",
            name="ck_status_change_from",
        ),
        CheckConstraint(_in("to_status", Status), name="ck_status_change_to"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"))
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))
    reason: Mapped[str | None] = mapped_column(String(200))
    changed_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Finding(Base):
    __tablename__ = "finding"
    __table_args__ = (
        CheckConstraint(_in("color", FindingColor), name="ck_finding_color"),
        CheckConstraint(
            f"color = '{FindingColor.OK}'"
            " OR (note IS NOT NULL AND length(trim(note)) > 0)",
            name="ck_finding_note",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"))
    technician_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    color: Mapped[str] = mapped_column(String(10))
    note: Mapped[str | None] = mapped_column(String(500))
    dtc_code: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # Teknisyenin seçtiği kontrol maddesi (FR-23); madde pasifleşse de bağ kalır.
    check_item_id: Mapped[int | None] = mapped_column(ForeignKey("check_item.id"))


class LineItem(Base):
    """İşçilik ya da parça kalemi; `unit_price_kurus` boşsa fiyatsız öneridir.

    İşçilikte `quantity_x100` süredir (saat), `unit_price_kurus` saat ücretidir.
    Onaylı kalemin fiyatı vardır (BR-10).
    """

    __tablename__ = "line_item"
    __table_args__ = (
        CheckConstraint(_in("kind", LineKind), name="ck_line_kind"),
        CheckConstraint(
            "typeof(quantity_x100) = 'integer'"
            f" AND quantity_x100 BETWEEN 1 AND {MAX_QUANTITY_X100}",
            name="ck_line_quantity",
        ),
        CheckConstraint(
            f"kind <> '{LineKind.LABOR}' OR quantity_x100 <= {MAX_HOURS_X100}",
            name="ck_line_labor_hours",
        ),
        CheckConstraint(_length("description", 1, 200), name="ck_line_description"),
        CheckConstraint(_length("unit", 1, 20), name="ck_line_unit"),
        CheckConstraint(
            f"unit_price_kurus IS NULL OR ({_whole_kurus('unit_price_kurus')})",
            name="ck_line_unit_price",
        ),
        CheckConstraint(_in("vat_rate", sorted(VAT_RATES)), name="ck_line_vat_rate"),
        CheckConstraint(
            _in("approval_status", ApprovalStatus), name="ck_line_approval_status"
        ),
        CheckConstraint(
            "approval_channel IS NULL OR " + _in("approval_channel", ApprovalChannel),
            name="ck_line_approval_channel",
        ),
        CheckConstraint(
            f"approval_status <> '{ApprovalStatus.APPROVED}'"
            " OR approval_channel IS NOT NULL",
            name="ck_line_approved_channel",
        ),
        CheckConstraint(
            f"approval_status <> '{ApprovalStatus.APPROVED}'"
            " OR unit_price_kurus IS NOT NULL",
            name="ck_line_approved_priced",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"))
    finding_id: Mapped[int | None] = mapped_column(ForeignKey("finding.id"))
    approval_id: Mapped[int | None] = mapped_column(ForeignKey("approval.id"))
    kind: Mapped[str] = mapped_column(String(10))
    description: Mapped[str] = mapped_column(String(200))
    quantity_x100: Mapped[int]
    unit: Mapped[str] = mapped_column(String(20))
    unit_price_kurus: Mapped[int | None]
    vat_rate: Mapped[int]
    approval_status: Mapped[str] = mapped_column(String(10))
    approval_channel: Mapped[str | None] = mapped_column(String(10))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # Teknisyenin "yapıldı" işareti (FR-27); yalnız onaylı kalemde.
    done_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    done_by_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))


class ApprovalLink(Base):
    """İş emri başına tek müşteri linki (BR-11, ADR-011).

    Anahtarın kendisi saklanmaz. Anahtar, sunucunun link anahtarıyla
    `token_seed`'den türetilir (HMAC-SHA256); veritabanında yalnız tohum ve
    anahtarın SHA-256 özeti durur. Veritabanını okuyan kişi linki kuramaz;
    danışman aynı linki yeniden görür (FR-11). Açılma zamanlarını müşteri
    sayfası yazar (BR-11).
    """

    __tablename__ = "approval_link"
    __table_args__ = (
        CheckConstraint("length(token_hash) = 64", name="ck_link_token_hash"),
        CheckConstraint(
            "length(token_seed) >= 43 AND length(token_seed) <= 64",
            name="ck_link_token_seed",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"), unique=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    token_seed: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    first_opened_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    last_opened_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class Signature(Base):
    """Çizilen imza: meta verisiz PNG ve özeti (BR-22, ADR-021).

    İmza değiştirilemez ve silinemez; iki tetikleyici `UPDATE` ve `DELETE`
    deyimini reddeder (`_SIGNATURE_TRIGGERS`).
    """

    __tablename__ = "signature"
    __table_args__ = (
        CheckConstraint(_in("signer_role", SignerRole), name="ck_signature_role"),
        CheckConstraint(_length("signer_name", 1, 100), name="ck_signature_name"),
        CheckConstraint(
            f"size_bytes BETWEEN 1 AND {SIGNATURE_MAX_BYTES}"
            " AND size_bytes = length(data)",
            name="ck_signature_size",
        ),
        CheckConstraint("length(sha256) = 64", name="ck_signature_sha256"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    signer_name: Mapped[str] = mapped_column(String(100))
    signer_role: Mapped[str] = mapped_column(String(20))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    size_bytes: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    signed_at: Mapped[datetime] = mapped_column(UTCDateTime)


def _immutable(table: str) -> list[DDL]:
    """Tablodaki `UPDATE` ve `DELETE` deyimini reddeden iki tetikleyici."""
    return [
        DDL(
            f"CREATE TRIGGER {table}_no_{verb.lower()} BEFORE {verb} ON {table}"
            f" BEGIN SELECT RAISE(ABORT, '{table} is immutable'); END"
        )
        for verb in ("UPDATE", "DELETE")
    ]


_SIGNATURE_TRIGGERS = _immutable("signature")
for _trigger in _SIGNATURE_TRIGGERS:
    event.listen(Signature.__table__, "after_create", _trigger)


class Approval(Base):
    """Müşteri kararı kaydı (BR-10, FR-12, FR-13).

    `approved_total_kurus` karar anında iş emrinin onaylı toplamının (KDV
    dahil) anlık kopyasıdır: müşterinin sayfada "Onaylanan toplam" olarak
    gördüğü ve imzaladığı tutar. Linkten gelen kararda beyan ve imza
    zorunludur; telefonla işlenen kararda imza yoktur, kaydeden danışman
    saklanır (BR-22).
    """

    __tablename__ = "approval"
    __table_args__ = (
        CheckConstraint(
            "typeof(approved_total_kurus) = 'integer' AND approved_total_kurus >= 0",
            name="ck_approval_total",
        ),
        CheckConstraint(
            _in("channel", (ApprovalChannel.LINK, ApprovalChannel.PHONE)),
            name="ck_approval_channel",
        ),
        CheckConstraint(
            f"channel <> '{ApprovalChannel.PHONE}' OR recorded_by_id IS NOT NULL",
            name="ck_approval_phone_recorder",
        ),
        CheckConstraint(
            _length("approver_name", 1, 100), name="ck_approval_approver_name"
        ),
        CheckConstraint(
            f"(channel = '{ApprovalChannel.LINK}') = (signature_id IS NOT NULL)",
            name="ck_approval_signature",
        ),
        CheckConstraint(
            f"channel <> '{ApprovalChannel.LINK}' OR declaration_accepted = 1",
            name="ck_approval_declaration",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"))
    channel: Mapped[str] = mapped_column(String(10))
    approver_name: Mapped[str] = mapped_column(String(100))
    declaration_accepted: Mapped[bool]
    approved_total_kurus: Mapped[int]
    recorded_by_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))
    signature_id: Mapped[int | None] = mapped_column(
        ForeignKey("signature.id"), unique=True
    )
    decided_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ServiceSlip(Base):
    """Kapanışta üretilen servis fişi (BR-14, BR-26, FR-14).

    Toplamlar kapanış anındaki onaylı kalemlerin anlık kopyasıdır; kalemler
    kapanıştan sonra değişmez, fiş onları okur. Teslim alanın imzası fişe
    bağlıdır (BR-22, ADR-021). Fiş değiştirilemez ve silinemez; iki
    tetikleyici `UPDATE` ve `DELETE` deyimini reddeder (`_SLIP_TRIGGERS`).
    Sonraki bakım isteğe bağlıdır; km'si çıkış km'sinden büyüktür (BR-26).
    Tarihin teslim gününden sonra olduğunu servis denetler (İstanbul günü).
    """

    __tablename__ = "service_slip"
    __table_args__ = (
        CheckConstraint(
            "total_kurus = total_net_kurus + total_vat_kurus", name="ck_slip_total"
        ),
        CheckConstraint("declaration_accepted = 1", name="ck_slip_declaration"),
        CheckConstraint(
            f"typeof(km_out) = 'integer' AND km_out BETWEEN 0 AND {MAX_KM}",
            name="ck_slip_km_out",
        ),
        CheckConstraint(
            "typeof(total_net_kurus) = 'integer' AND total_net_kurus >= 0"
            " AND typeof(total_vat_kurus) = 'integer' AND total_vat_kurus >= 0"
            " AND typeof(total_kurus) = 'integer'",
            name="ck_slip_amounts",
        ),
        CheckConstraint(
            _length("received_by_name", 1, 100), name="ck_slip_received_by_name"
        ),
        CheckConstraint(
            "next_service_km IS NULL OR (typeof(next_service_km) = 'integer'"
            f" AND next_service_km > km_out AND next_service_km <= {MAX_KM})",
            name="ck_slip_next_service_km",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"), unique=True)
    signature_id: Mapped[int] = mapped_column(ForeignKey("signature.id"), unique=True)
    delivered_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    km_out: Mapped[int]
    received_by_name: Mapped[str] = mapped_column(String(100))
    declaration_accepted: Mapped[bool]
    total_net_kurus: Mapped[int]
    total_vat_kurus: Mapped[int]
    total_kurus: Mapped[int]
    next_service_km: Mapped[int | None]
    next_service_date: Mapped[date | None] = mapped_column(Date)
    delivered_at: Mapped[datetime] = mapped_column(UTCDateTime)


_SLIP_TRIGGERS = _immutable("service_slip")
for _trigger in _SLIP_TRIGGERS:
    event.listen(ServiceSlip.__table__, "after_create", _trigger)


class Payment(Base):
    """Tahsilat ve ters kaydı (BR-17, BR-18, KT-4).

    Kayıt değiştirilemez ve silinemez (`_PAYMENT_TRIGGERS`). Yanlış tahsilat
    ters kayıtla düzeltilir: ters kayıt aynı tablodadır, `reverses_id` ilk
    kayda bağlıdır ve tekildir (bir tahsilatın en çok bir ters kaydı). Ters
    kaydın tutarı, yöntemi ve iş emri ilk kaydınkiyle aynıdır; ters kaydın ters
    kaydı yapılmaz. Bu iki kural `_PAYMENT_REVERSAL_TRIGGER`'dadır.
    """

    __tablename__ = "payment"
    __table_args__ = (
        CheckConstraint(_in("method", PaymentMethod), name="ck_payment_method"),
        CheckConstraint(
            "typeof(amount_kurus) = 'integer' AND amount_kurus > 0",
            name="ck_payment_amount",
        ),
        CheckConstraint(
            f"method <> '{PaymentMethod.CHEQUE_BOND}' OR due_date IS NOT NULL",
            name="ck_payment_due_date",
        ),
        CheckConstraint(
            "(reverses_id IS NULL) = (reason IS NULL)", name="ck_payment_reason"
        ),
        CheckConstraint(
            "reason IS NULL OR " + _length("reason", 1, 200),
            name="ck_payment_reason_length",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"))
    method: Mapped[str] = mapped_column(String(20))
    amount_kurus: Mapped[int]
    due_date: Mapped[date | None] = mapped_column(Date)
    reverses_id: Mapped[int | None] = mapped_column(
        ForeignKey("payment.id"), unique=True
    )
    reason: Mapped[str | None] = mapped_column(String(200))
    recorded_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    recorded_at: Mapped[datetime] = mapped_column(UTCDateTime)


# Plaka ve sahiplik kayıtları silinmez ve değişmez (BR-16).
for _model in (PlateRecord, Ownership):
    for _trigger in _immutable(_model.__tablename__):
        event.listen(_model.__table__, "after_create", _trigger)

_PAYMENT_TRIGGERS = _immutable("payment")
_PAYMENT_REVERSAL_TRIGGER = DDL(
    "CREATE TRIGGER payment_reversal_rules BEFORE INSERT ON payment"
    " WHEN NEW.reverses_id IS NOT NULL BEGIN"
    " SELECT RAISE(ABORT, 'payment reversal mismatch') WHERE NOT EXISTS ("
    " SELECT 1 FROM payment AS original WHERE original.id = NEW.reverses_id"
    " AND original.reverses_id IS NULL"
    " AND original.work_order_id = NEW.work_order_id"
    " AND original.amount_kurus = NEW.amount_kurus"
    " AND original.method = NEW.method); END"
)
for _trigger in (*_PAYMENT_TRIGGERS, _PAYMENT_REVERSAL_TRIGGER):
    event.listen(Payment.__table__, "after_create", _trigger)


class BillingParty(Base):
    """Müşterinin fatura kimliği (BR-07, BR-20, K6): TCKN (11) ya da VKN (10).

    Yalnız fatura için saklanır; ekranlarda maskelidir. Müşteri başına bir
    satır; fatura anındaki değer faturaya kopyalanır.
    """

    __tablename__ = "billing_party"
    __table_args__ = (
        CheckConstraint(
            "length(tax_id) IN (10, 11) AND tax_id NOT GLOB '*[^0-9]*'",
            name="ck_billing_tax_id",
        ),
        CheckConstraint(_length("title", 1, 200), name="ck_billing_title"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"), unique=True)
    tax_id: Mapped[str] = mapped_column(String(11))
    tax_office: Mapped[str | None] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Invoice(Base):
    """Fatura (BR-21, ADR-020): teslim edilen iş emrinin servis fişinden.

    Satıcı, alıcı ve tutarlar üretim anının kopyasıdır. Numara GİB biçimidir:
    3 karakter seri öneki, yıl, 9 haneli sıra. Gönderilmeden önce yalnız durum,
    gönderim zamanı, hata metni, alıcı ve tür değişir; gönderilmiş fatura hiç
    değişmez; fatura silinmez (`_INVOICE_TRIGGERS`).
    """

    __tablename__ = "invoice"
    __table_args__ = (
        CheckConstraint("kind IN ('e_fatura', 'e_arsiv')", name="ck_invoice_kind"),
        CheckConstraint(
            "send_status IN ('draft', 'sent', 'error')", name="ck_invoice_status"
        ),
        CheckConstraint("length(number) = 16", name="ck_invoice_number"),
        CheckConstraint(
            "total_kurus = total_net_kurus + total_vat_kurus",
            name="ck_invoice_total",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"), unique=True)
    number: Mapped[str] = mapped_column(String(16), unique=True)
    ettn: Mapped[str] = mapped_column(String(36), unique=True)
    kind: Mapped[str] = mapped_column(String(10))
    send_status: Mapped[str] = mapped_column(String(10), default="draft")
    seller_name: Mapped[str] = mapped_column(String(200))
    seller_vkn: Mapped[str] = mapped_column(String(10))
    seller_tax_office: Mapped[str] = mapped_column(String(100))
    seller_address: Mapped[str] = mapped_column(String(300))
    buyer_name: Mapped[str] = mapped_column(String(200))
    buyer_tax_id: Mapped[str] = mapped_column(String(11))
    buyer_tax_office: Mapped[str | None] = mapped_column(String(100))
    total_net_kurus: Mapped[int]
    total_vat_kurus: Mapped[int]
    total_kurus: Mapped[int]
    issued_at: Mapped[datetime] = mapped_column(UTCDateTime)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    error_message: Mapped[str | None] = mapped_column(String(500))


class InvoiceLine(Base):
    """Fatura kalemi: fişteki onaylı kalemin kopyası; değişmez."""

    __tablename__ = "invoice_line"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoice.id"))
    description: Mapped[str] = mapped_column(String(200))
    quantity_x100: Mapped[int]
    unit: Mapped[str] = mapped_column(String(20))
    unit_price_kurus: Mapped[int]
    vat_rate: Mapped[int]
    net_kurus: Mapped[int]
    vat_kurus: Mapped[int]


# Hata'daki faturada yalnız alıcı ve tür düzeltilir (UC-09 7a); geri kalanı
# taslak oluşurken sabitlenir.
_INVOICE_FIXED = (
    "work_order_id, number, ettn, seller_name, seller_vkn, seller_tax_office,"
    " seller_address, total_net_kurus, total_vat_kurus, total_kurus, issued_at,"
    " created_by_id"
)
_INVOICE_TRIGGERS = [
    DDL(
        "CREATE TRIGGER invoice_no_delete BEFORE DELETE ON invoice"
        " BEGIN SELECT RAISE(ABORT, 'invoice is immutable'); END"
    ),
    DDL(
        f"CREATE TRIGGER invoice_fixed BEFORE UPDATE OF {_INVOICE_FIXED} ON invoice"
        " BEGIN SELECT RAISE(ABORT, 'invoice is immutable'); END"
    ),
    DDL(
        "CREATE TRIGGER invoice_sent_locked BEFORE UPDATE ON invoice"
        " WHEN OLD.send_status = 'sent'"
        " BEGIN SELECT RAISE(ABORT, 'sent invoice is immutable'); END"
    ),
]
for _trigger in _INVOICE_TRIGGERS:
    event.listen(Invoice.__table__, "after_create", _trigger)
for _trigger in _immutable("invoice_line"):
    event.listen(InvoiceLine.__table__, "after_create", _trigger)


class ServicePackage(Base):
    """Hazır paket (BR-25): servisin tanımladığı adlı kalem listesi.

    Pakete eklenen kalemler iş emrine kopyalanır; paketin sonradan değişmesi
    ya da pasifleşmesi eklenmiş kalemleri değiştirmez.
    """

    __tablename__ = "service_package"
    __table_args__ = (CheckConstraint(_length("name", 1, 100), name="ck_package_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    active: Mapped[bool] = mapped_column(default=True)
    updated_by_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class PackageLine(Base):
    """Paket kalemi: iş emri kalemiyle aynı sınırlar (BR-02, BR-03); fiyatı
    her zaman vardır."""

    __tablename__ = "package_line"
    __table_args__ = (
        CheckConstraint(_in("kind", LineKind), name="ck_package_line_kind"),
        CheckConstraint(
            "typeof(quantity_x100) = 'integer'"
            f" AND quantity_x100 BETWEEN 1 AND {MAX_QUANTITY_X100}",
            name="ck_package_line_quantity",
        ),
        CheckConstraint(
            _length("description", 1, 200), name="ck_package_line_description"
        ),
        CheckConstraint(_length("unit", 1, 20), name="ck_package_line_unit"),
        CheckConstraint(_whole_kurus("unit_price_kurus"), name="ck_package_line_price"),
        CheckConstraint(
            _in("vat_rate", sorted(VAT_RATES)), name="ck_package_line_vat_rate"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("service_package.id"))
    position: Mapped[int]
    kind: Mapped[str] = mapped_column(String(10))
    description: Mapped[str] = mapped_column(String(200))
    quantity_x100: Mapped[int]
    unit: Mapped[str] = mapped_column(String(20))
    unit_price_kurus: Mapped[int]
    vat_rate: Mapped[int]


class CheckItem(Base):
    """Kontrol maddesi ve hazır notları (FR-23). Notlar satır başına bir
    nottur. Pasif madde yeni bulguda seçilemez; eski bulgular adını korur."""

    __tablename__ = "check_item"
    __table_args__ = (
        CheckConstraint(_length("name", 1, 100), name="ck_check_item_name"),
        CheckConstraint(
            f"notes IS NULL OR ({_length('notes', 1, 1000)})",
            name="ck_check_item_notes",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(String(1000))
    active: Mapped[bool] = mapped_column(default=True)
    position: Mapped[int]


class TimeEntry(Base):
    """İş sayacı aralığı (BR-24). Teknisyen başına en çok bir açık aralık
    (kısmi tekil dizin). Başlangıç ve bitiş telefonun zamanıdır; sunucunun
    kendi duraklatması sunucu zamanıdır."""

    __tablename__ = "time_entry"
    __table_args__ = (
        CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at", name="ck_time_entry_range"
        ),
        Index(
            "uq_time_entry_running",
            "technician_id",
            unique=True,
            sqlite_where=text("ended_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"))
    technician_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class SyncItem(Base):
    """Telefondan gelen öğenin kaydı (ADR-019): anahtar tekildir. Kaydedilmiş
    anahtar ikinci kez etki etmez (Ç1); reddedilmiş anahtar yeniden gelirse
    sonucu güncellenir."""

    __tablename__ = "sync_item"
    __table_args__ = (
        CheckConstraint(_in("kind", SyncKind), name="ck_sync_item_kind"),
        CheckConstraint(_in("result", SyncResult), name="ck_sync_item_result"),
        CheckConstraint(
            f"(result = '{SyncResult.REJECTED}') = (reason IS NOT NULL)",
            name="ck_sync_item_reason",
        ),
        CheckConstraint(
            "reason IS NULL OR " + _in("reason", SyncReason),
            name="ck_sync_item_reason_value",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(36), unique=True)
    technician_id: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_order.id"))
    kind: Mapped[str] = mapped_column(String(20))
    assignment_id: Mapped[int]
    sequence: Mapped[int]
    client_time: Mapped[datetime] = mapped_column(UTCDateTime)
    result: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(20))
    message: Mapped[str | None] = mapped_column(String(300))
    received_at: Mapped[datetime] = mapped_column(UTCDateTime)


class LoginAttempt(Base):
    """Giriş denemeleri (ADR-006).

    Hatalı deneme sayısı yalnız buradan, kullanıcı adına göre hesaplanır; var
    olan ve olmayan adlar aynı sayılır, böylece CAPTCHA'nın çıkması kullanıcı
    adının var olup olmadığını sızdırmaz.
    """

    __tablename__ = "login_attempt"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50))
    attempted_at: Mapped[datetime] = mapped_column(UTCDateTime)
    success: Mapped[bool]


class CaptchaChallenge(Base):
    """Girişte sorulan robot doğrulaması sorusu (ADR-006).

    Anahtarın yalnız SHA-256 özeti saklanır. Soru tek kullanımlıktır: yanıt
    denetlenince satır silinir; süresi geçen satırlar yeni soru üretilirken
    silinir.
    """

    __tablename__ = "captcha_challenge"
    __table_args__ = (
        CheckConstraint("length(token_hash) = 64", name="ck_captcha_token_hash"),
        CheckConstraint(
            "typeof(answer) = 'integer' AND answer BETWEEN 0 AND 99",
            name="ck_captcha_answer",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    answer: Mapped[int]
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ShopSettings(Base):
    """Servis bilgileri, fatura bilgileri ve varsayılanlar; tek satırdır (K1).

    Telefon 10 hanedir ve 0 ile başlamaz: sabit hat (2xx–4xx), 850 ve cep
    numarası kabul edilir. Fatura bilgileri isteğe bağlıdır; eksikse fatura
    oluşturulamaz (UC-09, 4b). VKN'nin denetim basamağını servis denetler
    (BR-20); şema yalnız 10 rakamı zorlar.
    """

    __tablename__ = "shop_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_settings_single_row"),
        CheckConstraint(_length("name", 1, 100), name="ck_settings_name"),
        CheckConstraint(_length("address", 1, 200), name="ck_settings_address"),
        CheckConstraint(
            "length(phone) = 10 AND phone NOT GLOB '0*'"
            " AND phone NOT GLOB '*[^0-9]*'",
            name="ck_settings_phone",
        ),
        CheckConstraint(_whole_kurus("hourly_rate_kurus"), name="ck_settings_rate"),
        CheckConstraint(
            _in("default_vat_rate", sorted(VAT_RATES)), name="ck_settings_vat_rate"
        ),
        CheckConstraint(
            f"city_district IS NULL OR {_length('city_district', 1, 100)}",
            name="ck_settings_city_district",
        ),
        CheckConstraint(
            f"legal_name IS NULL OR {_length('legal_name', 1, 200)}",
            name="ck_settings_legal_name",
        ),
        CheckConstraint(
            f"tax_office IS NULL OR {_length('tax_office', 1, 100)}",
            name="ck_settings_tax_office",
        ),
        CheckConstraint(
            "vkn IS NULL OR (length(vkn) = 10 AND vkn NOT GLOB '*[^0-9]*')",
            name="ck_settings_vkn",
        ),
        CheckConstraint(
            "invoice_prefix IS NULL OR (length(invoice_prefix) = 3"
            " AND invoice_prefix NOT GLOB '*[^A-Z0-9]*')",
            name="ck_settings_invoice_prefix",
        ),
        CheckConstraint(
            _in("promise_default", PromiseDefault), name="ck_settings_promise"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(10))
    address: Mapped[str] = mapped_column(String(200))
    hourly_rate_kurus: Mapped[int]
    default_vat_rate: Mapped[int]
    city_district: Mapped[str | None] = mapped_column(String(100))
    legal_name: Mapped[str | None] = mapped_column(String(200))
    tax_office: Mapped[str | None] = mapped_column(String(100))
    vkn: Mapped[str | None] = mapped_column(String(10))
    invoice_prefix: Mapped[str | None] = mapped_column(String(3))
    promise_default: Mapped[str] = mapped_column(
        String(20), default=PromiseDefault.NONE
    )
    # Ayarları son kaydeden ve zamanı (FR-02); ekranda görünür.
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))
    updated_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class SchemaVersion(Base):
    """Veritabanındaki şema sürümü; tek satırdır (ADR-014)."""

    __tablename__ = "schema_version"
    __table_args__ = (CheckConstraint("id = 1", name="ck_schema_version_single"),)

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    version: Mapped[int]
