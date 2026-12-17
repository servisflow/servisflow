"""Listeler ve müşteri kartı (UC-11, FR-21, FR-22, BR-06, BR-17).

İş emirleri, araçlar ve müşteriler sayfalı listelenir; arama ve süzgeç önce
veritabanında uygulanır. Ödeme durumu ve bakiye kalemlerden ve tahsilatlardan
hesaplanır (KT-4); ödeme durumuna göre süzgeç bu hesaptan sonra uygulanır.
Teslim edilmiş ve iptal edilmiş iş emirleri de listelenir. Listeler yalnız masa
personeline açıktır.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Generic, TypeVar

from sqlalchemy import Select, String, func, or_, select
from sqlalchemy.orm import Session

from servisflow.repository.codes import ApprovalStatus, PaymentStatus
from servisflow.repository.db import search_fold
from servisflow.repository.models import (
    CLOSED_STATUSES,
    ApprovalLink,
    ConsentChange,
    Customer,
    LineItem,
    OdometerReading,
    Payment,
    Vehicle,
    WorkOrder,
)
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import NotFoundError, ValidationError
from servisflow.services.payments import payment_status
from servisflow.services.text import clean_text
from servisflow.services.vehicles import normalize_phone
from servisflow.services.workflow import Status
from servisflow.services.workorders import totals

PAGE_SIZE = 20
MAX_PAGE = 10_000
CUSTOMER_NOT_FOUND = "Müşteri bulunamadı."
NAME_INVALID = "Ad soyad 1–100 karakter olmalıdır."
PAGE_INVALID = "Sayfa numarası geçersiz."


T = TypeVar("T")


@dataclass(frozen=True)
class Page(Generic[T]):
    rows: list[T]
    total: int
    page: int
    page_size: int = PAGE_SIZE


@dataclass(frozen=True)
class Money:
    total_kurus: int
    balance_kurus: int
    status: PaymentStatus


@dataclass(frozen=True)
class WorkOrderRow:
    work_order: WorkOrder
    vehicle: Vehicle
    customer: Customer
    money: Money


@dataclass(frozen=True)
class VehicleRow:
    vehicle: Vehicle
    customer: Customer
    last_km: int | None
    open_order: WorkOrder | None
    last_visit: datetime | None


@dataclass(frozen=True)
class CustomerRow:
    customer: Customer
    vehicle_count: int
    open_orders: int
    balance_kurus: int


@dataclass(frozen=True)
class CustomerCard:
    customer: Customer
    vehicles: list[Vehicle]
    work_orders: list[WorkOrderRow]
    balance_kurus: int
    consent_history: list[ConsentChange]


def _page_number(page: int) -> int:
    if not 1 <= page <= MAX_PAGE:
        raise ValidationError(PAGE_INVALID, field="page")
    return page


def order_money(session: Session, ids: list[int]) -> dict[int, Money]:
    """İş emirlerinin onaylı toplamı, bakiyesi ve ödeme durumu (KT-4)."""
    lines: dict[int, list[LineItem]] = defaultdict(list)
    for line in session.scalars(
        select(LineItem).where(LineItem.work_order_id.in_(ids))
    ):
        lines[line.work_order_id].append(line)
    paid: dict[int, int] = defaultdict(int)
    for payment in session.scalars(
        select(Payment).where(Payment.work_order_id.in_(ids))
    ):
        sign = -1 if payment.reverses_id else 1
        paid[payment.work_order_id] += sign * payment.amount_kurus
    result = {}
    for work_order_id in ids:
        total = totals(lines[work_order_id]).approved.total_kurus
        result[work_order_id] = Money(
            total,
            total - paid[work_order_id],
            payment_status(total, paid[work_order_id]),
        )
    return result


def _text_filter(query: Select, q: str) -> Select:
    text = " ".join(q.split())
    if not text:
        return query
    plate = "".join(ch for ch in text.upper() if ch.isalnum())
    folded = func.search_fold(Customer.full_name, type_=String)
    conditions = [folded.contains(search_fold(text), autoescape=True)]
    if plate:
        conditions.append(Vehicle.plate_normalized.contains(plate, autoescape=True))
    digits = "".join(ch for ch in text if ch.isdigit())
    if len(digits) >= 4:
        conditions.append(Customer.phone.contains(digits[-10:], autoescape=True))
    return query.where(or_(*conditions))


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, ISTANBUL)


def work_order_list(
    session: Session,
    actor: Actor,
    *,
    q: str = "",
    status: Status | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    paid: PaymentStatus | None = None,
    page: int = 1,
) -> Page[WorkOrderRow]:
    """S14: iş emirleri, en yeni önce; durum, açılış günü ve ödeme durumu süzgeci."""
    require(actor, Action.MANAGE_WORK_ORDER)
    page = _page_number(page)
    query = (
        select(WorkOrder, Vehicle, Customer)
        .join(Vehicle, WorkOrder.vehicle_id == Vehicle.id)
        .join(Customer, Vehicle.customer_id == Customer.id)
    )
    query = _text_filter(query, q)
    if status is not None:
        query = query.where(WorkOrder.status == status)
    if date_from is not None:
        query = query.where(WorkOrder.opened_at >= _day_start(date_from))
    if date_to is not None:
        query = query.where(
            WorkOrder.opened_at < _day_start(date_to) + timedelta(days=1)
        )
    rows = session.execute(
        query.order_by(WorkOrder.opened_at.desc(), WorkOrder.id.desc())
    ).all()
    money = order_money(session, [work_order.id for work_order, _, _ in rows])
    matched = [
        WorkOrderRow(work_order, vehicle, customer, money[work_order.id])
        for work_order, vehicle, customer in rows
        if paid is None or money[work_order.id].status is paid
    ]
    start = (page - 1) * PAGE_SIZE
    return Page(matched[start : start + PAGE_SIZE], len(matched), page)


def _paged(session: Session, query: Select, page: int) -> tuple[list, int]:
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = session.execute(query.limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE)).all()
    return rows, total


def vehicle_list(
    session: Session, actor: Actor, *, q: str = "", page: int = 1
) -> Page[VehicleRow]:
    """S15: araçlar, plakaya göre; son km, açık iş emri ve son ziyaret."""
    require(actor, Action.MANAGE_VEHICLES)
    page = _page_number(page)
    query = _text_filter(
        select(Vehicle, Customer).join(Customer, Vehicle.customer_id == Customer.id),
        q,
    ).order_by(Vehicle.plate_normalized)
    rows, total = _paged(session, query, page)
    ids = [vehicle.id for vehicle, _ in rows]
    last_km = dict(
        session.execute(
            select(OdometerReading.vehicle_id, func.max(OdometerReading.km))
            .where(OdometerReading.vehicle_id.in_(ids))
            .group_by(OdometerReading.vehicle_id)
        ).all()
    )
    orders: dict[int, list[WorkOrder]] = defaultdict(list)
    for order in session.scalars(
        select(WorkOrder)
        .where(WorkOrder.vehicle_id.in_(ids))
        .order_by(WorkOrder.opened_at.desc())
    ):
        orders[order.vehicle_id].append(order)
    result = []
    for vehicle, customer in rows:
        history = orders[vehicle.id]
        open_order = next((o for o in history if o.status not in CLOSED_STATUSES), None)
        last_visit = history[0].opened_at if history else None
        result.append(
            VehicleRow(
                vehicle, customer, last_km.get(vehicle.id), open_order, last_visit
            )
        )
    return Page(result, total, page)


def customer_list(
    session: Session, actor: Actor, *, q: str = "", page: int = 1
) -> Page[CustomerRow]:
    """S16: müşteriler, ada göre; araç sayısı, açık iş emri ve toplam bakiye."""
    require(actor, Action.MANAGE_VEHICLES)
    page = _page_number(page)
    query = select(Customer)
    text = " ".join(q.split())
    if text:
        folded = func.search_fold(Customer.full_name, type_=String)
        digits = "".join(ch for ch in text if ch.isdigit())
        conditions = [folded.contains(search_fold(text), autoescape=True)]
        if len(digits) >= 4:
            conditions.append(Customer.phone.contains(digits[-10:], autoescape=True))
        query = query.where(or_(*conditions))
    query = query.order_by(Customer.full_name, Customer.id)
    rows, total = _paged(session, query, page)
    result = []
    for (customer,) in rows:
        vehicles = list(
            session.scalars(select(Vehicle).where(Vehicle.customer_id == customer.id))
        )
        orders = _orders_of(session, [v.id for v in vehicles])
        money = order_money(session, [o.id for o in orders])
        result.append(
            CustomerRow(
                customer,
                len(vehicles),
                sum(o.status not in CLOSED_STATUSES for o in orders),
                sum(m.balance_kurus for m in money.values()),
            )
        )
    return Page(result, total, page)


def _orders_of(session: Session, vehicle_ids: list[int]) -> list[WorkOrder]:
    return list(
        session.scalars(
            select(WorkOrder)
            .where(WorkOrder.vehicle_id.in_(vehicle_ids))
            .order_by(WorkOrder.opened_at.desc(), WorkOrder.id.desc())
        )
    )


def _customer(session: Session, customer_id: int) -> Customer:
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise NotFoundError(CUSTOMER_NOT_FOUND)
    return customer


def customer_card(session: Session, actor: Actor, customer_id: int) -> CustomerCard:
    """S16b: müşteri, araçları, iş emirleri ve bakiyesi; izinler ve geçmişi."""
    require(actor, Action.MANAGE_VEHICLES)
    customer = _customer(session, customer_id)
    vehicles = list(
        session.scalars(
            select(Vehicle)
            .where(Vehicle.customer_id == customer.id)
            .order_by(Vehicle.plate_normalized)
        )
    )
    by_id = {vehicle.id: vehicle for vehicle in vehicles}
    orders = _orders_of(session, list(by_id))
    money = order_money(session, [order.id for order in orders])
    rows = [
        WorkOrderRow(order, by_id[order.vehicle_id], customer, money[order.id])
        for order in orders
    ]
    history = list(
        session.scalars(
            select(ConsentChange)
            .where(ConsentChange.customer_id == customer.id)
            .order_by(ConsentChange.changed_at.desc(), ConsentChange.id.desc())
        )
    )
    return CustomerCard(
        customer,
        vehicles,
        rows,
        sum(row.money.balance_kurus for row in rows),
        history,
    )


def _consent(
    session: Session,
    clock: Clock,
    actor: Actor,
    customer: Customer,
    kind: str,
    value: bool,
) -> None:
    """İzin değiştiyse yeni değeri ve zamanı yazar; eski değer geçmişte kalır."""
    current = (
        customer.contact_consent if kind == "contact" else customer.campaign_consent
    )
    if current == value:
        return
    now = clock.now()
    if kind == "contact":
        customer.contact_consent, customer.contact_consent_at = value, now
    else:
        customer.campaign_consent, customer.campaign_consent_at = value, now
    session.add(
        ConsentChange(
            customer_id=customer.id,
            kind=kind,
            value=value,
            changed_by_id=actor.staff_id,
            changed_at=now,
        )
    )


def update_customer(
    session: Session,
    clock: Clock,
    actor: Actor,
    customer_id: int,
    *,
    full_name: str,
    phone: str,
    contact_consent: bool,
    campaign_consent: bool,
) -> Customer:
    """Müşteri bilgisi ve izinleri (UC-11 4, 4a, 4b; BR-06)."""
    require(actor, Action.MANAGE_VEHICLES)
    customer = _customer(session, customer_id)
    try:
        name = clean_text(full_name, 1, 100, NAME_INVALID, collapse=True)
    except ValidationError as error:
        raise ValidationError(str(error), field="full_name") from None
    try:
        number = normalize_phone(phone)
    except ValidationError as error:
        raise ValidationError(str(error), field="phone") from None
    customer.full_name, customer.phone = name, number
    _consent(session, clock, actor, customer, "contact", contact_consent)
    _consent(session, clock, actor, customer, "campaign", campaign_consent)
    session.flush()
    return customer


__all__ = [
    "Page",
    "WorkOrderRow",
    "customer_card",
    "customer_list",
    "update_customer",
    "vehicle_list",
    "work_order_list",
]


@dataclass(frozen=True)
class BoardExtra:
    """Danışman panosundaki kartın ekleri (FR-24): müşteri, onaylı toplam,
    ödeme durumu, onay bekleyen kalem sayısı ve müşteri linkinin durumu."""

    customer_name: str
    approved_total_kurus: int
    payment_status: PaymentStatus
    proposed_count: int
    link_sent: bool
    link_opened_at: datetime | None


def board_extras(
    session: Session, actor: Actor, ids: list[int]
) -> dict[int, BoardExtra]:
    require(actor, Action.VIEW_BOARD)
    money = order_money(session, ids)
    proposed: dict[int, int] = defaultdict(int)
    for work_order_id in session.scalars(
        select(LineItem.work_order_id).where(
            LineItem.work_order_id.in_(ids),
            LineItem.approval_status == ApprovalStatus.PROPOSED,
        )
    ):
        proposed[work_order_id] += 1
    links = {
        link.work_order_id: link
        for link in session.scalars(
            select(ApprovalLink).where(ApprovalLink.work_order_id.in_(ids))
        )
    }
    names = dict(
        session.execute(
            select(WorkOrder.id, Customer.full_name)
            .join(Vehicle, Vehicle.id == WorkOrder.vehicle_id)
            .join(Customer, Customer.id == Vehicle.customer_id)
            .where(WorkOrder.id.in_(ids))
        ).all()
    )
    return {
        work_order_id: BoardExtra(
            customer_name=names[work_order_id],
            approved_total_kurus=money[work_order_id].total_kurus,
            payment_status=money[work_order_id].status,
            proposed_count=proposed[work_order_id],
            link_sent=work_order_id in links,
            link_opened_at=(
                links[work_order_id].last_opened_at if work_order_id in links else None
            ),
        )
        for work_order_id in ids
    }
