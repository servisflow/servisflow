"""Liste ve müşteri kartı yolları (UC-11, FR-21, FR-22).

Masa yoludur (`require_desk`). Listeler sayfalıdır (sayfa başına 20 satır).
Telefon listede ve kartta maskelidir; müşteri kartı düzenlenirken tam telefon
yalnız düzenleme alanına gelir.
"""

from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, StrictBool

from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    require_desk,
)
from servisflow.api.workorders import TEXT_LIMIT
from servisflow.services import lists
from servisflow.services.lists import PaymentStatus
from servisflow.services.vehicles import (
    CustomerKind,
    format_phone,
    format_plate,
    mask_phone,
)
from servisflow.services.workflow import Status

router = APIRouter(
    prefix="/api/lists", tags=["lists"], dependencies=[Depends(require_desk)]
)
customers = APIRouter(
    prefix="/api/customers", tags=["lists"], dependencies=[Depends(require_desk)]
)

QUERY_LIMIT = 100


class MoneyOut(BaseModel):
    total_kurus: int
    balance_kurus: int
    status: PaymentStatus


class OrderListRowOut(BaseModel):
    id: int
    number: str
    status: Status
    plate: str
    plate_foreign: bool
    vehicle: str
    customer_id: int
    customer_name: str
    opened_at: datetime
    promised_at: datetime | None
    money: MoneyOut


class OrderListPageOut(BaseModel):
    rows: list[OrderListRowOut]
    total: int
    page: int
    page_size: int


class VehicleRowOut(BaseModel):
    id: int
    plate: str
    plate_foreign: bool
    vehicle: str
    customer_id: int
    customer_name: str
    last_km: int | None
    open_order_id: int | None
    open_order_number: str | None
    open_order_status: Status | None
    last_visit: datetime | None


class VehiclePageOut(BaseModel):
    rows: list[VehicleRowOut]
    total: int
    page: int
    page_size: int


class CustomerRowOut(BaseModel):
    id: int
    full_name: str
    kind: CustomerKind
    phone_masked: str
    vehicle_count: int
    open_orders: int
    balance_kurus: int


class CustomerPageOut(BaseModel):
    rows: list[CustomerRowOut]
    total: int
    page: int
    page_size: int


class CardVehicleOut(BaseModel):
    id: int
    plate: str
    plate_foreign: bool
    vehicle: str


class ConsentChangeOut(BaseModel):
    kind: str
    value: bool
    changed_at: datetime


class CustomerCardOut(BaseModel):
    id: int
    full_name: str
    kind: CustomerKind
    phone: str
    phone_masked: str
    contact_consent: bool
    contact_consent_at: datetime | None
    campaign_consent: bool
    campaign_consent_at: datetime | None
    created_at: datetime
    vehicles: list[CardVehicleOut]
    work_orders: list[OrderListRowOut]
    balance_kurus: int
    consent_history: list[ConsentChangeOut]


class CustomerIn(BaseModel):
    full_name: str = Field(max_length=TEXT_LIMIT)
    phone: str = Field(max_length=TEXT_LIMIT)
    contact_consent: StrictBool
    campaign_consent: StrictBool


def _vehicle_name(vehicle) -> str:
    year = f" {vehicle.model_year}" if vehicle.model_year else ""
    return f"{vehicle.brand} {vehicle.model}{year}"


def _order_row(row: lists.WorkOrderRow) -> OrderListRowOut:
    order, vehicle = row.work_order, row.vehicle
    return OrderListRowOut(
        id=order.id,
        number=order.number,
        status=Status(order.status),
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        vehicle=_vehicle_name(vehicle),
        customer_id=row.customer.id,
        customer_name=row.customer.full_name,
        opened_at=order.opened_at,
        promised_at=order.promised_at,
        money=MoneyOut(**vars(row.money)),
    )


@router.get("/work-orders")
def work_orders(
    session: DbSession,
    actor: CurrentActor,
    q: str = Query(default="", max_length=QUERY_LIMIT),
    status: Status | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    paid: PaymentStatus | None = None,
    page: int = Query(default=1, ge=1, le=lists.MAX_PAGE),
) -> OrderListPageOut:
    result = lists.work_order_list(
        session,
        actor,
        q=q,
        status=status,
        date_from=date_from,
        date_to=date_to,
        paid=paid,
        page=page,
    )
    return OrderListPageOut(
        rows=[_order_row(row) for row in result.rows],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.get("/vehicles")
def vehicles(
    session: DbSession,
    actor: CurrentActor,
    q: str = Query(default="", max_length=QUERY_LIMIT),
    page: int = Query(default=1, ge=1, le=lists.MAX_PAGE),
) -> VehiclePageOut:
    result = lists.vehicle_list(session, actor, q=q, page=page)
    return VehiclePageOut(
        rows=[
            VehicleRowOut(
                id=row.vehicle.id,
                plate=format_plate(
                    row.vehicle.plate_normalized, row.vehicle.plate_foreign
                ),
                plate_foreign=row.vehicle.plate_foreign,
                vehicle=_vehicle_name(row.vehicle),
                customer_id=row.customer.id,
                customer_name=row.customer.full_name,
                last_km=row.last_km,
                open_order_id=row.open_order.id if row.open_order else None,
                open_order_number=row.open_order.number if row.open_order else None,
                open_order_status=(
                    Status(row.open_order.status) if row.open_order else None
                ),
                last_visit=row.last_visit,
            )
            for row in result.rows
        ],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.get("/customers")
def customer_rows(
    session: DbSession,
    actor: CurrentActor,
    q: str = Query(default="", max_length=QUERY_LIMIT),
    page: int = Query(default=1, ge=1, le=lists.MAX_PAGE),
) -> CustomerPageOut:
    result = lists.customer_list(session, actor, q=q, page=page)
    return CustomerPageOut(
        rows=[
            CustomerRowOut(
                id=row.customer.id,
                full_name=row.customer.full_name,
                kind=CustomerKind(row.customer.kind),
                phone_masked=mask_phone(row.customer.phone),
                vehicle_count=row.vehicle_count,
                open_orders=row.open_orders,
                balance_kurus=row.balance_kurus,
            )
            for row in result.rows
        ],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


def _card(card: lists.CustomerCard) -> CustomerCardOut:
    customer = card.customer
    return CustomerCardOut(
        id=customer.id,
        full_name=customer.full_name,
        kind=CustomerKind(customer.kind),
        phone=format_phone(customer.phone),
        phone_masked=mask_phone(customer.phone),
        contact_consent=customer.contact_consent,
        contact_consent_at=customer.contact_consent_at,
        campaign_consent=customer.campaign_consent,
        campaign_consent_at=customer.campaign_consent_at,
        created_at=customer.created_at,
        vehicles=[
            CardVehicleOut(
                id=vehicle.id,
                plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
                plate_foreign=vehicle.plate_foreign,
                vehicle=_vehicle_name(vehicle),
            )
            for vehicle in card.vehicles
        ],
        work_orders=[_order_row(row) for row in card.work_orders],
        balance_kurus=card.balance_kurus,
        consent_history=[
            ConsentChangeOut(kind=c.kind, value=c.value, changed_at=c.changed_at)
            for c in card.consent_history
        ],
    )


@customers.get("/{customer_id}")
def customer_card(
    customer_id: RecordId, session: DbSession, actor: CurrentActor
) -> CustomerCardOut:
    return _card(lists.customer_card(session, actor, customer_id))


@customers.put("/{customer_id}")
def update_customer(
    customer_id: RecordId,
    body: CustomerIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> CustomerCardOut:
    lists.update_customer(
        session,
        clock,
        actor,
        customer_id,
        full_name=body.full_name,
        phone=body.phone,
        contact_consent=body.contact_consent,
        campaign_consent=body.campaign_consent,
    )
    return _card(lists.customer_card(session, actor, customer_id))
