"""Genel arama, hızlı araç kaydı ve araç kartı yolları (UC-02; FR-03, FR-04, FR-15)."""

from datetime import date, datetime

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from servisflow.api.deps import ClockDep, CurrentActor, DbSession, RecordId
from servisflow.services import vehicles, workorders
from servisflow.services.vehicles import (
    CustomerKind,
    LineKind,
    MatchReason,
    NewCustomer,
    Status,
    format_phone,
    format_plate,
    mask_phone,
)

router = APIRouter(prefix="/api", tags=["vehicles"])

# İstek metinleri için üst sınır; asıl uzunluk kuralları servis katmanındadır
# ve alan hatası olarak döner. Bu sınır yalnız aşırı büyük gövdeyi keser.
TEXT_LIMIT = 200
QUERY_LIMIT = 100


class SearchHitOut(BaseModel):
    vehicle_id: int
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    owner_name: str
    owner_phone_masked: str
    reasons: list[MatchReason]


class SearchOut(BaseModel):
    """`truncated`: sınırdan fazla araç eşleşti; ön yüz aramayı daraltmayı önerir."""

    hits: list[SearchHitOut]
    plate_candidate: str | None
    plate_candidate_foreign: bool
    truncated: bool


class CustomerOut(BaseModel):
    id: int
    full_name: str
    phone_masked: str
    kind: CustomerKind


class ExistingOwnerIn(BaseModel):
    customer_id: RecordId


class NewOwnerIn(BaseModel):
    full_name: str = Field(max_length=TEXT_LIMIT)
    phone: str = Field(max_length=TEXT_LIMIT)
    kind: CustomerKind
    contact_consent: bool


class VehicleIn(BaseModel):
    plate: str = Field(max_length=TEXT_LIMIT)
    plate_foreign: bool = False
    brand: str = Field(max_length=TEXT_LIMIT)
    model: str = Field(max_length=TEXT_LIMIT)
    vin: str | None = Field(default=None, max_length=TEXT_LIMIT)
    model_year: int | None = None
    color: str | None = Field(default=None, max_length=TEXT_LIMIT)
    owner: ExistingOwnerIn | NewOwnerIn


class CreatedOut(BaseModel):
    id: int


class OwnerOut(BaseModel):
    id: int
    full_name: str
    phone: str
    kind: CustomerKind
    contact_consent: bool


class WorkOrderRowOut(BaseModel):
    id: int
    number: str
    status: Status
    opened_at: datetime
    km_in: int
    complaint: str


class DeferredLineOut(BaseModel):
    id: int
    kind: LineKind
    description: str
    work_order_number: str
    deferred_at: datetime | None


class LastReadingOut(BaseModel):
    km: int
    read_at: datetime


class OpenWorkOrderOut(BaseModel):
    id: int
    number: str


class VehicleCardOut(BaseModel):
    """`last_reading` kabul formunun km denetimi içindir; `open_work_order` varsa
    yeni kabul başlatılamaz (BR-08)."""

    id: int
    plate: str
    plate_foreign: bool
    vin: str | None
    brand: str
    model: str
    model_year: int | None
    color: str | None
    owner: OwnerOut
    work_orders: list[WorkOrderRowOut]
    deferred_lines: list[DeferredLineOut]
    last_reading: LastReadingOut | None
    open_work_order: OpenWorkOrderOut | None
    next_service_km: int | None  # son teslimin fişinden (BR-26)
    next_service_date: date | None


def _hit(hit: vehicles.SearchHit) -> SearchHitOut:
    vehicle = hit.vehicle
    return SearchHitOut(
        vehicle_id=vehicle.id,
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        brand=vehicle.brand,
        model=vehicle.model,
        model_year=vehicle.model_year,
        owner_name=hit.owner.full_name,
        owner_phone_masked=mask_phone(hit.owner.phone),
        reasons=list(hit.reasons),
    )


@router.get("/search")
def search(
    session: DbSession,
    actor: CurrentActor,
    q: str = Query(default="", max_length=QUERY_LIMIT),
) -> SearchOut:
    result = vehicles.search(session, actor, q)
    return SearchOut(
        hits=[_hit(hit) for hit in result.hits],
        plate_candidate=result.plate_candidate,
        plate_candidate_foreign=result.plate_candidate_foreign,
        truncated=result.truncated,
    )


@router.get("/customers")
def customers(
    session: DbSession,
    actor: CurrentActor,
    q: str = Query(default="", max_length=QUERY_LIMIT),
) -> list[CustomerOut]:
    return [
        CustomerOut(
            id=customer.id,
            full_name=customer.full_name,
            phone_masked=mask_phone(customer.phone),
            kind=CustomerKind(customer.kind),
        )
        for customer in vehicles.search_customers(session, actor, q)
    ]


@router.post("/vehicles", status_code=201)
def register(
    body: VehicleIn, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> CreatedOut:
    owner = (
        body.owner.customer_id
        if isinstance(body.owner, ExistingOwnerIn)
        else NewCustomer(**body.owner.model_dump())
    )
    vehicle = vehicles.register_vehicle(
        session,
        clock,
        actor,
        plate=body.plate,
        plate_foreign=body.plate_foreign,
        brand=body.brand,
        model=body.model,
        owner=owner,
        vin=body.vin,
        model_year=body.model_year,
        color=body.color,
    )
    return CreatedOut(id=vehicle.id)


@router.get("/vehicles/{vehicle_id}")
def vehicle_card(
    vehicle_id: RecordId, session: DbSession, actor: CurrentActor
) -> VehicleCardOut:
    card = vehicles.vehicle_card(session, actor, vehicle_id)
    vehicle, owner = card.vehicle, card.owner
    reading, current = card.last_reading, card.open_work_order
    return VehicleCardOut(
        id=vehicle.id,
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        vin=vehicle.vin,
        brand=vehicle.brand,
        model=vehicle.model,
        model_year=vehicle.model_year,
        color=vehicle.color,
        owner=OwnerOut(
            id=owner.id,
            full_name=owner.full_name,
            phone=format_phone(owner.phone),
            kind=CustomerKind(owner.kind),
            contact_consent=owner.contact_consent,
        ),
        work_orders=[WorkOrderRowOut(**vars(row)) for row in card.work_orders],
        deferred_lines=[DeferredLineOut(**vars(row)) for row in card.deferred_lines],
        last_reading=reading and LastReadingOut(km=reading.km, read_at=reading.read_at),
        open_work_order=current
        and OpenWorkOrderOut(id=current.id, number=current.number),
        next_service_km=card.next_service_km,
        next_service_date=card.next_service_date,
    )


class PlateEntryOut(BaseModel):
    plate: str
    plate_foreign: bool
    started_at: datetime
    ended_at: datetime | None


class OwnerEntryOut(BaseModel):
    customer_id: int
    full_name: str
    started_at: datetime
    ended_at: datetime | None


class ReadingEntryOut(BaseModel):
    km: int
    read_at: datetime
    source: str
    work_order_number: str | None


class VehicleHistoryOut(BaseModel):
    plates: list[PlateEntryOut]
    owners: list[OwnerEntryOut]
    readings: list[ReadingEntryOut]


class PlateIn(BaseModel):
    plate: str = Field(max_length=TEXT_LIMIT)
    plate_foreign: bool = False


class OwnerChangeIn(BaseModel):
    owner: ExistingOwnerIn | NewOwnerIn


@router.get("/vehicles/{vehicle_id}/history")
def vehicle_history(
    vehicle_id: RecordId, session: DbSession, actor: CurrentActor
) -> VehicleHistoryOut:
    """Plaka, sahiplik ve km geçmişi (FR-26)."""
    history = vehicles.vehicle_history(session, actor, vehicle_id)
    return VehicleHistoryOut(
        plates=[PlateEntryOut(**vars(row)) for row in history.plates],
        owners=[OwnerEntryOut(**vars(row)) for row in history.owners],
        readings=[ReadingEntryOut(**vars(row)) for row in history.readings],
    )


@router.put("/vehicles/{vehicle_id}/plate")
def change_plate(
    vehicle_id: RecordId,
    body: PlateIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> VehicleHistoryOut:
    vehicles.change_plate(
        session, clock, actor, vehicle_id, body.plate, body.plate_foreign
    )
    return vehicle_history(vehicle_id, session, actor)


@router.put("/vehicles/{vehicle_id}/owner")
def change_owner(
    vehicle_id: RecordId,
    body: OwnerChangeIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> VehicleHistoryOut:
    owner = (
        body.owner.customer_id
        if isinstance(body.owner, ExistingOwnerIn)
        else NewCustomer(**body.owner.model_dump())
    )
    vehicles.change_owner(session, clock, actor, vehicle_id, owner)
    return vehicle_history(vehicle_id, session, actor)


@router.post("/lines/{line_id}/copy", status_code=201)
def copy_deferred_line(
    line_id: RecordId, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> CreatedOut:
    """ "Yeni teklife ekle" (FR-26): açık iş emrinde önerildi kalem."""
    item = workorders.copy_deferred_line(session, clock, actor, line_id)
    return CreatedOut(id=item.work_order_id)
