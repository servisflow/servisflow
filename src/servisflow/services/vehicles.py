"""Araç bulma, hızlı araç kaydı ve araç kartı (UC-02; FR-03, FR-04, FR-15).

Plaka, şasi numarası ve telefon burada normalize edilir (BR-04, BR-05, BR-06).
Arama, `_CRITERIA` tablosundaki ölçütleri tek sorguda sıralar (önce tam
eşleşmeler) ve bir aracı eşleştiği bütün ölçütlerin adıyla döndürür. Müşteriden
yalnız ad, telefon, tür ve iletişim izni alınır (BR-07). Araç ve müşteri
silinmez (BR-16).
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import ColumnElement, String, case, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from servisflow.repository.codes import ApprovalStatus, CustomerKind, LineKind, Status
from servisflow.repository.db import search_fold
from servisflow.repository.models import (
    MIN_MODEL_YEAR,
    Approval,
    Customer,
    Intake,
    LineItem,
    OdometerReading,
    Ownership,
    PlateRecord,
    ServiceSlip,
    Vehicle,
    WorkOrder,
)
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import DuplicateError, NotFoundError, ValidationError
from servisflow.services.intake import last_reading, open_work_order
from servisflow.services.text import clean_text

SEARCH_LIMIT = 50
CUSTOMER_LIMIT = 20
SEARCH_MIN = 2
PHONE_SEARCH_MIN = 4
VIN_SEARCH_MIN = 6
BRAND_MAX = MODEL_MAX = 50
COLOR_MAX = 30
NAME_MAX = 100

PLATE_REQUIRED = "Plaka zorunludur."
PLATE_TURKISH_LETTER = (
    "Plakada Türkçe harf olamaz: Ç, Ğ, ı, İ, Ö, Ş, Ü yerine C, G, I, O, S, U yazın."
)
PLATE_CHARS = "Plaka yalnız Latin harf (A–Z), rakam, boşluk ve tire içerir."
TURKISH_PLATE_INVALID = (
    "Plaka biçimi geçersiz: il kodu (01–81), 1–3 harf, 2–4 rakam olmalıdır."
)
FOREIGN_PLATE_INVALID = "Yabancı plaka 2–12 harf ve rakamdan oluşmalıdır."
VIN_INVALID = "Şasi numarası 17 karakter olmalı; I, O ve Q harflerini içermez."
PHONE_INVALID = "Telefon 5 ile başlayan 10 haneli bir numara olmalıdır."
VEHICLE_NOT_FOUND = "Araç bulunamadı."
CUSTOMER_NOT_FOUND = "Müşteri bulunamadı."

_ASCII_ALNUM = re.compile(r"[0-9A-Za-z]+")
_TURKISH_PLATE = re.compile(r"(0[1-9]|[1-7][0-9]|8[01])([A-Z]{1,3})([0-9]{2,4})")
_FOREIGN_PLATE = re.compile(r"[0-9A-Z]{2,12}")
_VIN = re.compile(r"[0-9A-HJ-NPR-Z]{17}")
_PHONE_SEPARATORS = re.compile(r"[\s\-()]")
# `\d` Unicode rakamlarını da kabul eder; veritabanı yalnız ASCII rakam saklar.
_MOBILE = re.compile(r"5[0-9]{9}")
_PHONE_QUERY = re.compile(r"[0-9\s\-()]+")
# Plakada ayraç: aramada da kayıtta da boşluk ve tire atılır (BR-04).
_PLATE_SEPARATORS = re.compile(r"[\s\-]")
_TURKISH_LETTERS = frozenset("çğıöşüÇĞİÖŞÜ")
_TURKISH_PLATE_START = re.compile(r"(0[1-9]|[1-7][0-9]|8[01])[A-Z]")


class MatchReason(StrEnum):
    """Aramada aracın neden listelendiği (FR-03)."""

    PLATE = "plate"
    VIN = "vin"
    PHONE = "phone"
    NAME = "name"


@dataclass(frozen=True)
class NewCustomer:
    """Hızlı kayıtta girilen yeni sahip; TCKN ve VKN alınmaz (BR-07)."""

    full_name: str
    phone: str
    kind: CustomerKind
    contact_consent: bool


@dataclass(frozen=True)
class SearchHit:
    vehicle: Vehicle
    owner: Customer
    reasons: tuple[MatchReason, ...]


@dataclass(frozen=True)
class SearchResult:
    """Eşleşen araçlar ve girdi plaka biçimindeyse plakanın normalize hâli.

    `plate_candidate`, sonuç yokken "Yeni araç kaydı" formunun plaka alanını
    doldurmak içindir (FR-03); `plate_candidate_foreign` yabancı plaka
    işaretini de doldurur. `truncated`, sınırdan fazla araç eşleştiğini
    gösterir; ön yüz aramayı daraltmayı önerir.
    """

    hits: list[SearchHit]
    plate_candidate: str | None
    truncated: bool = False
    plate_candidate_foreign: bool = False


@dataclass(frozen=True)
class WorkOrderSummary:
    id: int
    number: str
    status: Status
    opened_at: datetime
    km_in: int
    complaint: str


@dataclass(frozen=True)
class DeferredLine:
    id: int
    kind: LineKind
    description: str
    work_order_number: str
    deferred_at: datetime | None


@dataclass(frozen=True)
class VehicleCard:
    """Araç kartı (FR-15): iş emirleri yeniden eskiye, ertelenen kalemler ayrı.

    `last_reading` kabul formunun km denetimi, `open_work_order` kabul başlatma
    içindir: açık iş emri varken yeni kabul başlatılmaz (BR-08). Sonraki bakım
    son teslimin servis fişindendir (BR-26); girilmediyse boştur.
    """

    vehicle: Vehicle
    owner: Customer
    work_orders: list[WorkOrderSummary]
    deferred_lines: list[DeferredLine]
    last_reading: OdometerReading | None
    open_work_order: WorkOrder | None
    next_service_km: int | None
    next_service_date: date | None


# --- Normalizasyon (BR-04, BR-05, BR-06) -------------------------------------


def normalize_plate(raw: str, foreign: bool = False) -> str:
    """Boşluk ve tireleri atar, Latin büyük harfe çevirir; biçimi denetler (BR-04).

    Aramanın kabul ettiği yazım (`35-XYZ-99`) kayıtta da geçer. Türkçe harf
    büyütülmeden reddedilir: Python'da `"ı".upper()` `"I"` verir, önce büyütmek
    `34 abı 12` girişini sessizce geçirirdi.
    """
    text = _PLATE_SEPARATORS.sub("", raw or "")
    if not text:
        raise ValidationError(PLATE_REQUIRED)
    if not _ASCII_ALNUM.fullmatch(text):
        turkish = any(char in _TURKISH_LETTERS for char in text)
        raise ValidationError(PLATE_TURKISH_LETTER if turkish else PLATE_CHARS)
    plate = text.upper()
    if foreign and not _FOREIGN_PLATE.fullmatch(plate):
        raise ValidationError(FOREIGN_PLATE_INVALID)
    if not foreign and not _TURKISH_PLATE.fullmatch(plate):
        raise ValidationError(TURKISH_PLATE_INVALID)
    return plate


def format_plate(plate: str, foreign: bool = False) -> str:
    """Türk plakasını üzerinde yazıldığı gibi gösterir: `34ABC123` → `34 ABC 123`."""
    parts = None if foreign else _TURKISH_PLATE.fullmatch(plate)
    return " ".join(parts.groups()) if parts else plate


def normalize_vin(raw: str | None) -> str | None:
    """Şasi numarası isteğe bağlıdır; girilirse 17 karakter, I, O, Q yok (BR-05)."""
    text = "".join((raw or "").split())
    if not text:
        return None
    vin = text.upper()
    if not _ASCII_ALNUM.fullmatch(text) or not _VIN.fullmatch(vin):
        raise ValidationError(VIN_INVALID)
    return vin


def normalize_phone(raw: str) -> str:
    """Boşluk, tire, parantez ve baştaki 0 atılır; 5 ile başlayan 10 hane (BR-06)."""
    digits = _PHONE_SEPARATORS.sub("", raw or "")
    if digits.startswith("0"):
        digits = digits[1:]
    if not _MOBILE.fullmatch(digits):
        raise ValidationError(PHONE_INVALID)
    return digits


def format_phone(phone: str) -> str:
    """`5321234567` → `0532 123 45 67`."""
    return f"0{phone[:3]} {phone[3:6]} {phone[6:8]} {phone[8:]}"


def mask_phone(phone: str) -> str:
    """Listede telefonun yalnız başı ve sonu görünür: `0532 *** ** 67`."""
    return f"0{phone[:3]} *** ** {phone[8:]}"


# --- Arama (FR-03, NFR-11) ---------------------------------------------------


@dataclass(frozen=True)
class _Match:
    """Bir ölçütün koşulu. `exact`, aranan kimliğin tam eşleşmesidir: tam plaka,
    şasinin sonu ya da tam telefon. Tam eşleşmeler listede önce gelir."""

    condition: ColumnElement[bool]
    exact: ColumnElement[bool] | None = None


def _plate_condition(text: str) -> _Match | None:
    key = _PLATE_SEPARATORS.sub("", text)
    if len(key) < SEARCH_MIN or not _ASCII_ALNUM.fullmatch(key):
        return None
    plate = key.upper()
    return _Match(
        Vehicle.plate_normalized.contains(plate, autoescape=True),
        Vehicle.plate_normalized == plate,
    )


def _vin_condition(text: str) -> _Match | None:
    key = "".join(text.split())
    if len(key) < VIN_SEARCH_MIN or not _ASCII_ALNUM.fullmatch(key):
        return None
    suffix = Vehicle.vin.endswith(key.upper(), autoescape=True)
    return _Match(suffix, suffix)


def _partial_phone(digits: str) -> ColumnElement[bool]:
    """Numaranın bir parçası. Baştaki 0 numaranın başını gösterir: "0532" 532 ile
    başlayan numarayı bulur; "0001" ise numaranın içinde aranır."""
    inside = Customer.phone.contains(digits, autoescape=True)
    if not digits.startswith("0"):
        return inside
    return or_(inside, Customer.phone.startswith(digits[1:], autoescape=True))


def _phone_condition(text: str) -> _Match | None:
    if not _PHONE_QUERY.fullmatch(text):
        return None
    digits = _PHONE_SEPARATORS.sub("", text)
    if len(digits) < PHONE_SEARCH_MIN:
        return None
    try:
        equal = Customer.phone == normalize_phone(digits)
    except ValidationError:
        return _Match(_partial_phone(digits))
    return _Match(equal, equal)


def _name_condition(text: str) -> _Match | None:
    key = search_fold(" ".join(text.split()))
    if len(key) < SEARCH_MIN or not any(c.isalpha() for c in key):
        return None
    folded = func.search_fold(Customer.full_name, type_=String)
    return _Match(folded.contains(key, autoescape=True))


# Sıra, tam eşleşmelerden sonraki önceliktir: önce plaka eşleşmeleri gelir.
_CRITERIA: tuple[tuple[MatchReason, Callable[[str], _Match | None]], ...] = (
    (MatchReason.PLATE, _plate_condition),
    (MatchReason.VIN, _vin_condition),
    (MatchReason.PHONE, _phone_condition),
    (MatchReason.NAME, _name_condition),
)


def _foreign_candidate(key: str) -> str | None:
    """Harf ve rakam içeren, Türk plakası gibi başlamayan girdi yabancı plaka
    olabilir; "34AA" gibi yarım Türk plakası ya da yalnız ad önerilmez."""
    if key.isalpha() or key.isdigit() or _TURKISH_PLATE_START.match(key.upper()):
        return None
    try:
        return normalize_plate(key, foreign=True)
    except ValidationError:
        return None


def _plate_candidate(text: str, found: bool) -> tuple[str | None, bool]:
    """Yeni kayıt formunun plaka önerisi ve yabancı plaka işareti (FR-03).

    Türk plakası biçimindeki girdi (tireli de) her zaman önerilir; yabancı
    plaka yalnız sonuç yoksa önerilir.
    """
    key = _PLATE_SEPARATORS.sub("", text)
    try:
        return format_plate(normalize_plate(key)), False
    except ValidationError:
        foreign = None if found else _foreign_candidate(key)
        return foreign, foreign is not None


def _vehicles_with_owner():
    return select(Vehicle.id).join(Customer, Vehicle.customer_id == Customer.id)


def _ranked_ids(session: Session, matches: list[tuple[MatchReason, _Match]]):
    """Eşleşen araçlar: önce tam eşleşmeler, sonra ölçüt sırası, sonra plaka.

    Sınırın bir fazlası okunur; fazlası varsa sonuç kesilmiş demektir.
    """
    exact = [match.exact for _, match in matches if match.exact is not None]
    ranks = [(or_(*exact), 0)] if exact else []
    ranks += [(match.condition, i) for i, (_, match) in enumerate(matches, 1)]
    query = (
        _vehicles_with_owner()
        .where(or_(*(match.condition for _, match in matches)))
        .order_by(case(*ranks), Vehicle.plate_normalized)
        .limit(SEARCH_LIMIT + 1)
    )
    return list(session.scalars(query))


def _reasons(
    session: Session, matches: list[tuple[MatchReason, _Match]], ids: list[int]
) -> dict[int, tuple[MatchReason, ...]]:
    """Listelenen her aracın eşleştiği bütün ölçütler, ölçüt sırasıyla."""
    found: dict[int, list[MatchReason]] = {vehicle_id: [] for vehicle_id in ids}
    for reason, match in matches:
        query = _vehicles_with_owner().where(match.condition, Vehicle.id.in_(ids))
        for vehicle_id in session.scalars(query):
            found[vehicle_id].append(reason)
    return {vehicle_id: tuple(reasons) for vehicle_id, reasons in found.items()}


def search(session: Session, actor: Actor, text: str) -> SearchResult:
    """Plaka, şasinin son 6 hanesi, telefon ya da müşteri adıyla arar (FR-03).

    En fazla `SEARCH_LIMIT` araç döner; daha fazlası varsa `truncated` doğrudur.
    Girdi 2 karakterden kısaysa sonuç yoktur.
    """
    require(actor, Action.MANAGE_VEHICLES)
    text = " ".join((text or "").split())
    if len(text) < SEARCH_MIN:
        return SearchResult(hits=[], plate_candidate=None)
    matches = [
        (reason, match)
        for reason, match_for in _CRITERIA
        if (match := match_for(text)) is not None
    ]
    ids = _ranked_ids(session, matches) if matches else []
    truncated = len(ids) > SEARCH_LIMIT
    ids = ids[:SEARCH_LIMIT]
    reasons = _reasons(session, matches, ids)
    rows = session.execute(
        select(Vehicle, Customer)
        .join(Customer, Vehicle.customer_id == Customer.id)
        .where(Vehicle.id.in_(ids))
    )
    by_id = {vehicle.id: (vehicle, owner) for vehicle, owner in rows}
    hits = [SearchHit(*by_id[i], reasons=reasons[i]) for i in ids]
    plate, foreign = _plate_candidate(text, bool(hits))
    return SearchResult(hits, plate, truncated, foreign)


def search_customers(session: Session, actor: Actor, text: str) -> list[Customer]:
    """Hızlı kayıtta sahip seçmek için müşteriyi ad ya da telefonla arar (FR-04)."""
    require(actor, Action.MANAGE_VEHICLES)
    text = " ".join((text or "").split())
    conditions = [
        match.condition
        for match in (_phone_condition(text), _name_condition(text))
        if match is not None
    ]
    if len(text) < SEARCH_MIN or not conditions:
        return []
    return list(
        session.scalars(
            select(Customer)
            .where(or_(*conditions))
            .order_by(Customer.full_name, Customer.id)
            .limit(CUSTOMER_LIMIT)
        )
    )


# --- Hızlı kayıt (FR-04) -----------------------------------------------------


def _for_field(field: str, parse: Callable, *args, **kwargs):
    """Normalizasyon hatasını isteğin alanına bağlar; ön yüz alanın altında gösterir."""
    try:
        return parse(*args, **kwargs)
    except ValidationError as exc:
        raise ValidationError(str(exc), field=field) from exc


def _text(
    field: str, value: str | None, label: str, maximum: int, minimum: int = 1
) -> str:
    """Denetim karakteri, boşlukların teke inmesi ve uzunluk ortak `clean_text`'te;
    hata isteğin alanına bağlanır."""
    message = f"{label} 1–{maximum} karakter olmalıdır."
    return _for_field(
        field, clean_text, value, minimum, maximum, message, collapse=True
    )


def _optional_text(
    field: str, value: str | None, label: str, maximum: int
) -> str | None:
    """Boş ya da yalnız boşluk olan alan girilmemiş sayılır."""
    return _text(field, value, label, maximum, minimum=0) or None


def _model_year(clock: Clock, year: int | None) -> int | None:
    latest = clock.now().astimezone(ISTANBUL).year + 1
    if year is not None and not MIN_MODEL_YEAR <= year <= latest:
        raise ValidationError(
            f"Model yılı {MIN_MODEL_YEAR}–{latest} arasında olmalıdır.",
            field="model_year",
        )
    return year


def _new_customer(clock: Clock, owner: NewCustomer) -> Customer:
    return Customer(
        full_name=_text("owner.full_name", owner.full_name, "Ad soyad", NAME_MAX),
        phone=_for_field("owner.phone", normalize_phone, owner.phone),
        kind=CustomerKind(owner.kind),
        contact_consent=owner.contact_consent,
        contact_consent_at=clock.now(),
        created_at=clock.now(),
    )


def _owner(session: Session, clock: Clock, owner: int | NewCustomer) -> Customer:
    if isinstance(owner, NewCustomer):
        return _new_customer(clock, owner)
    customer = session.get(Customer, owner)
    if customer is None:
        raise NotFoundError(CUSTOMER_NOT_FOUND, field="owner")
    return customer


def _reject_duplicates(session: Session, vehicle: Vehicle) -> None:
    """Aynı plaka ya da şasi kayıtlıysa var olan aracın kimliğiyle reddeder."""
    plate_owner = session.scalar(
        select(Vehicle.id).where(Vehicle.plate_normalized == vehicle.plate_normalized)
    )
    if plate_owner is not None:
        plate = format_plate(vehicle.plate_normalized, vehicle.plate_foreign)
        raise DuplicateError(
            f"{plate} plakası zaten kayıtlı.", field="plate", existing_id=plate_owner
        )
    vin_owner = vehicle.vin and session.scalar(
        select(Vehicle.id).where(Vehicle.vin == vehicle.vin)
    )
    if vin_owner:
        raise DuplicateError(
            "Bu şasi numarası başka bir araçta kayıtlı.",
            field="vin",
            existing_id=vin_owner,
        )


def register_vehicle(
    session: Session,
    clock: Clock,
    actor: Actor,
    plate: str,
    plate_foreign: bool,
    brand: str,
    model: str,
    owner: int | NewCustomer,
    vin: str | None = None,
    model_year: int | None = None,
    color: str | None = None,
) -> Vehicle:
    """Aracı ve gerekiyorsa yeni sahibini tek işlemde kaydeder (FR-04).

    Bütün alanlar yazmadan önce denetlenir; ilk hatalı alan `field` ile döner.
    Aynı plaka ya da şasi tekil kısıta takılır; iç işlem (savepoint) yalnız bu
    kaydı geri alır ve `DuplicateError` var olan aracın kimliğiyle döner.
    """
    require(actor, Action.MANAGE_VEHICLES)
    vehicle = Vehicle(
        plate_normalized=_for_field("plate", normalize_plate, plate, plate_foreign),
        plate_foreign=plate_foreign,
        brand=_text("brand", brand, "Marka", BRAND_MAX),
        model=_text("model", model, "Model", MODEL_MAX),
        vin=_for_field("vin", normalize_vin, vin),
        model_year=_model_year(clock, model_year),
        color=_optional_text("color", color, "Renk", COLOR_MAX),
        created_at=clock.now(),
    )
    customer = _owner(session, clock, owner)
    try:
        with session.begin_nested():
            session.add(customer)
            session.flush()
            vehicle.customer_id = customer.id
            session.add(vehicle)
    except IntegrityError:
        _reject_duplicates(session, vehicle)
        raise
    return vehicle


# --- Araç kartı (FR-15) ------------------------------------------------------


def _work_orders(session: Session, vehicle_id: int) -> list[WorkOrderSummary]:
    rows = session.execute(
        select(WorkOrder, Intake)
        .join(Intake, WorkOrder.intake_id == Intake.id)
        .where(Intake.vehicle_id == vehicle_id)
        .order_by(WorkOrder.opened_at.desc(), WorkOrder.id.desc())
    )
    return [
        WorkOrderSummary(
            id=work_order.id,
            number=work_order.number,
            status=Status(work_order.status),
            opened_at=work_order.opened_at,
            km_in=intake.km_in,
            complaint=intake.complaint,
        )
        for work_order, intake in rows
    ]


def _deferred_lines(session: Session, vehicle_id: int) -> list[DeferredLine]:
    rows = session.execute(
        select(LineItem, WorkOrder.number, Approval.decided_at)
        .join(WorkOrder, LineItem.work_order_id == WorkOrder.id)
        .join(Intake, WorkOrder.intake_id == Intake.id)
        .outerjoin(Approval, LineItem.approval_id == Approval.id)
        .where(
            Intake.vehicle_id == vehicle_id,
            LineItem.approval_status == ApprovalStatus.DEFERRED,
        )
        .order_by(WorkOrder.opened_at.desc(), LineItem.id)
    )
    return [
        DeferredLine(
            id=line.id,
            kind=LineKind(line.kind),
            description=line.description,
            work_order_number=number,
            deferred_at=decided_at,
        )
        for line, number, decided_at in rows
    ]


def _last_slip(session: Session, vehicle_id: int) -> ServiceSlip | None:
    """Aracın son teslimindeki servis fişi."""
    return session.scalar(
        select(ServiceSlip)
        .join(WorkOrder, ServiceSlip.work_order_id == WorkOrder.id)
        .where(WorkOrder.vehicle_id == vehicle_id)
        .order_by(ServiceSlip.delivered_at.desc(), ServiceSlip.id.desc())
        .limit(1)
    )


def vehicle_card(session: Session, actor: Actor, vehicle_id: int) -> VehicleCard:
    """Araç, sahibi, geçmiş iş emirleri ve ertelenen kalemler (FR-15)."""
    require(actor, Action.MANAGE_VEHICLES)
    vehicle = session.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise NotFoundError(VEHICLE_NOT_FOUND)
    slip = _last_slip(session, vehicle_id)
    return VehicleCard(
        vehicle=vehicle,
        owner=session.get(Customer, vehicle.customer_id),
        work_orders=_work_orders(session, vehicle_id),
        deferred_lines=_deferred_lines(session, vehicle_id),
        last_reading=last_reading(session, vehicle_id),
        open_work_order=open_work_order(session, vehicle_id),
        next_service_km=slip and slip.next_service_km,
        next_service_date=slip and slip.next_service_date,
    )


# --- Plaka ve sahip değişikliği, geçmiş (FR-26, ADR-014) -----------------------


@dataclass(frozen=True)
class PlateEntry:
    plate: str
    plate_foreign: bool
    started_at: datetime
    ended_at: datetime | None  # None: güncel plaka


@dataclass(frozen=True)
class OwnerEntry:
    customer_id: int
    full_name: str
    started_at: datetime
    ended_at: datetime | None


@dataclass(frozen=True)
class ReadingEntry:
    km: int
    read_at: datetime
    source: str
    work_order_number: str | None


@dataclass(frozen=True)
class VehicleHistory:
    plates: list[PlateEntry]
    owners: list[OwnerEntry]
    readings: list[ReadingEntry]


def _current_start(session: Session, model, vehicle: Vehicle) -> datetime:
    """Güncel değerin başlangıcı: son değişiklik ya da aracın kaydı."""
    last = session.scalar(
        select(func.max(model.ended_at)).where(model.vehicle_id == vehicle.id)
    )
    return last or vehicle.created_at


def _vehicle(session: Session, vehicle_id: int) -> Vehicle:
    vehicle = session.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise NotFoundError(VEHICLE_NOT_FOUND)
    return vehicle


def vehicle_history(session: Session, actor: Actor, vehicle_id: int) -> VehicleHistory:
    """Plaka, sahiplik ve km geçmişi; yeniden eskiye (FR-26)."""
    require(actor, Action.MANAGE_VEHICLES)
    vehicle = _vehicle(session, vehicle_id)
    plates = [
        PlateEntry(
            format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
            vehicle.plate_foreign,
            _current_start(session, PlateRecord, vehicle),
            None,
        )
    ] + [
        PlateEntry(
            format_plate(row.plate_normalized, row.plate_foreign),
            row.plate_foreign,
            row.started_at,
            row.ended_at,
        )
        for row in session.scalars(
            select(PlateRecord)
            .where(PlateRecord.vehicle_id == vehicle_id)
            .order_by(PlateRecord.ended_at.desc(), PlateRecord.id.desc())
        )
    ]
    owner = session.get(Customer, vehicle.customer_id)
    owners = [
        OwnerEntry(
            owner.id, owner.full_name, _current_start(session, Ownership, vehicle), None
        )
    ] + [
        OwnerEntry(customer.id, customer.full_name, row.started_at, row.ended_at)
        for row, customer in session.execute(
            select(Ownership, Customer)
            .join(Customer, Customer.id == Ownership.customer_id)
            .where(Ownership.vehicle_id == vehicle_id)
            .order_by(Ownership.ended_at.desc(), Ownership.id.desc())
        )
    ]
    readings = [
        ReadingEntry(reading.km, reading.read_at, reading.source, number)
        for reading, number in session.execute(
            select(OdometerReading, WorkOrder.number)
            .outerjoin(WorkOrder, WorkOrder.id == OdometerReading.work_order_id)
            .where(OdometerReading.vehicle_id == vehicle_id)
            .order_by(OdometerReading.read_at.desc(), OdometerReading.id.desc())
        )
    ]
    return VehicleHistory(plates, owners, readings)


def change_plate(
    session: Session,
    clock: Clock,
    actor: Actor,
    vehicle_id: int,
    plate: str,
    plate_foreign: bool,
) -> Vehicle:
    """Yeni plaka BR-04'e göre tekildir; eski plaka geçmişte kalır (FR-26)."""
    require(actor, Action.MANAGE_VEHICLES)
    vehicle = _vehicle(session, vehicle_id)
    normalized = _for_field("plate", normalize_plate, plate, plate_foreign)
    if (normalized, plate_foreign) == (vehicle.plate_normalized, vehicle.plate_foreign):
        return vehicle
    other = session.scalar(
        select(Vehicle.id).where(
            Vehicle.plate_normalized == normalized, Vehicle.id != vehicle_id
        )
    )
    if other is not None:
        raise DuplicateError(
            f"{format_plate(normalized, plate_foreign)} plakası zaten kayıtlı.",
            field="plate",
            existing_id=other,
        )
    now = clock.now()
    session.add(
        PlateRecord(
            vehicle_id=vehicle_id,
            plate_normalized=vehicle.plate_normalized,
            plate_foreign=vehicle.plate_foreign,
            started_at=_current_start(session, PlateRecord, vehicle),
            ended_at=now,
            changed_by_id=actor.staff_id,
        )
    )
    vehicle.plate_normalized, vehicle.plate_foreign = normalized, plate_foreign
    session.flush()
    return vehicle


def change_owner(
    session: Session,
    clock: Clock,
    actor: Actor,
    vehicle_id: int,
    owner: int | NewCustomer,
) -> Vehicle:
    """Araç başka müşteriye geçer; eski sahip geçmişte kalır (FR-26)."""
    require(actor, Action.MANAGE_VEHICLES)
    vehicle = _vehicle(session, vehicle_id)
    customer = _owner(session, clock, owner)
    session.add(customer)
    session.flush()
    if customer.id == vehicle.customer_id:
        return vehicle
    now = clock.now()
    session.add(
        Ownership(
            vehicle_id=vehicle_id,
            customer_id=vehicle.customer_id,
            started_at=_current_start(session, Ownership, vehicle),
            ended_at=now,
            changed_by_id=actor.staff_id,
        )
    )
    vehicle.customer_id = customer.id
    session.flush()
    return vehicle
