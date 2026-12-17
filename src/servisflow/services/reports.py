"""Raporlar ve yönetici panosu (UC-10, FR-20, BR-27).

Bütün sayılar kayıtlı veriden hesaplanır; hiçbiri saklanmaz. Tarih aralığı
İstanbul günleridir (BR-15), iki uç da dahil.

- Ciro: aralıkta teslim edilen iş emirlerinin servis fişi toplamı (onaylı
  kalemler, KDV dahil); teslim gününe yazılır.
- Ortalama teslim süresi: aralıkta teslim edilenlerde kabulden teslime.
- Ek iş onay oranı: aralıkta müşteri kararı verilmiş (onay kaydına bağlı)
  kalemlerde onaylananların oranı; karar yoksa oran yoktur.
- Açık ve geciken iş emri, teknisyen yükü ve açık bakiye bugünün durumudur.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from servisflow.repository.codes import ApprovalStatus, LineKind, Role
from servisflow.repository.models import (
    CLOSED_STATUSES,
    Approval,
    Customer,
    Intake,
    LineItem,
    ServiceSlip,
    Staff,
    Vehicle,
    WorkOrder,
)
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import ValidationError
from servisflow.services.lists import order_money
from servisflow.services.vehicles import format_plate
from servisflow.services.workflow import Status

MAX_DAYS = 366
RANGE_INVALID = (
    f"Tarih aralığı geçersiz: başlangıç bitişten sonra olamaz ve aralık en çok"
    f" {MAX_DAYS} gündür."
)


@dataclass(frozen=True)
class DayRevenue:
    day: date
    total_kurus: int


@dataclass(frozen=True)
class TechnicianLoad:
    """Teknisyenin açık işleri ve onaylı işçilik süresi; `name` None ise
    atanmamış iş emirleridir."""

    name: str | None
    open_jobs: int
    labor_x100: int


@dataclass(frozen=True)
class LateJob:
    work_order_id: int
    number: str
    plate: str
    plate_foreign: bool
    status: Status
    promised_at: datetime
    late_minutes: int


@dataclass(frozen=True)
class OpenBalance:
    work_order_id: int
    number: str
    customer_id: int
    customer_name: str
    balance_kurus: int
    days: int  # teslimden bu yana geçen İstanbul günü


@dataclass(frozen=True)
class Dashboard:
    start: date
    end: date
    revenue_kurus: int
    delivered_count: int
    previous_revenue_kurus: int
    open_count: int
    late_count: int
    average_delivery_minutes: int | None
    approved_lines: int
    deferred_lines: int
    approval_percent: int | None
    receivable_kurus: int
    daily: list[DayRevenue]
    technicians: list[TechnicianLoad]
    late_jobs: list[LateJob]
    open_balances: list[OpenBalance]


def _bounds(start: date, end: date) -> tuple[datetime, datetime]:
    """İstanbul günlerinin UTC başı ve (bitişten sonraki günün) başı."""
    first = datetime.combine(start, time(), tzinfo=ISTANBUL)
    after = datetime.combine(end + timedelta(days=1), time(), tzinfo=ISTANBUL)
    return first.astimezone(timezone.utc), after.astimezone(timezone.utc)


def _slips(session: Session, start: date, end: date) -> list[ServiceSlip]:
    first, after = _bounds(start, end)
    return list(
        session.scalars(
            select(ServiceSlip).where(
                ServiceSlip.delivered_at >= first, ServiceSlip.delivered_at < after
            )
        )
    )


def _daily(slips: list[ServiceSlip], start: date, end: date) -> list[DayRevenue]:
    totals: Counter[date] = Counter()
    for slip in slips:
        totals[slip.delivered_at.astimezone(ISTANBUL).date()] += slip.total_kurus
    days = (end - start).days + 1
    return [
        DayRevenue(start + timedelta(days=i), totals[start + timedelta(days=i)])
        for i in range(days)
    ]


def _average_minutes(session: Session, slips: list[ServiceSlip]) -> int | None:
    """Kabulden teslime ortalama dakika (BR-27); teslim yoksa None."""
    if not slips:
        return None
    total = timedelta()
    for slip in slips:
        work_order = session.get(WorkOrder, slip.work_order_id)
        received = session.get(Intake, work_order.intake_id).handed_over_at
        total += slip.delivered_at - received
    return int(total.total_seconds()) // 60 // len(slips)


def _decisions(session: Session, start: date, end: date) -> tuple[int, int]:
    """Aralıkta müşteri kararı verilmiş kalemler: (onaylanan, ertelenen)."""
    first, after = _bounds(start, end)
    statuses = session.scalars(
        select(LineItem.approval_status)
        .join(Approval, LineItem.approval_id == Approval.id)
        .where(Approval.decided_at >= first, Approval.decided_at < after)
    )
    counts = Counter(statuses)
    return counts[ApprovalStatus.APPROVED], counts[ApprovalStatus.DEFERRED]


def _percent(part: int, whole: int) -> int | None:
    """Yuvarlanmış yüzde; payda 0 ise None ("—", UC-10 3a)."""
    return None if whole == 0 else (part * 200 + whole) // (whole * 2)


def _open_orders(session: Session) -> list[WorkOrder]:
    return list(
        session.scalars(
            select(WorkOrder)
            .where(WorkOrder.status.not_in(CLOSED_STATUSES))
            .order_by(WorkOrder.promised_at, WorkOrder.id)
        )
    )


def _plate(session: Session, work_order: WorkOrder) -> tuple[str, bool]:
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    return (
        format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        vehicle.plate_foreign,
    )


def _late_jobs(
    session: Session, orders: list[WorkOrder], now: datetime
) -> list[LateJob]:
    jobs = []
    for order in orders:
        if order.promised_at is None or order.promised_at >= now:
            continue
        plate, foreign = _plate(session, order)
        jobs.append(
            LateJob(
                work_order_id=order.id,
                number=order.number,
                plate=plate,
                plate_foreign=foreign,
                status=Status(order.status),
                promised_at=order.promised_at,
                late_minutes=int((now - order.promised_at).total_seconds()) // 60,
            )
        )
    return jobs


def _technicians(session: Session, orders: list[WorkOrder]) -> list[TechnicianLoad]:
    """Aktif teknisyen başına açık iş ve onaylı işçilik saati; atanmamışlar
    son satırdadır."""
    jobs: Counter[int | None] = Counter(order.technician_id for order in orders)
    labor: defaultdict[int | None, int] = defaultdict(int)
    by_order = {order.id: order.technician_id for order in orders}
    if by_order:
        for line in session.scalars(
            select(LineItem).where(
                LineItem.work_order_id.in_(by_order),
                LineItem.kind == LineKind.LABOR,
                LineItem.approval_status == ApprovalStatus.APPROVED,
            )
        ):
            labor[by_order[line.work_order_id]] += line.quantity_x100
    staff = session.scalars(
        select(Staff)
        .where(Staff.role == Role.TECHNICIAN, Staff.active.is_(True))
        .order_by(Staff.full_name)
    )
    rows = [TechnicianLoad(s.full_name, jobs[s.id], labor[s.id]) for s in staff]
    rows.sort(key=lambda row: (-row.open_jobs, row.name or ""))
    if jobs[None]:
        rows.append(TechnicianLoad(None, jobs[None], labor[None]))
    return rows


def _open_balances(session: Session, today: date) -> list[OpenBalance]:
    """Teslim edilmiş iş emirlerinin 0'dan büyük bakiyeleri (BR-27)."""
    delivered = list(
        session.scalars(select(WorkOrder).where(WorkOrder.status == Status.DELIVERED))
    )
    money = order_money(session, [order.id for order in delivered])
    rows = []
    for order in delivered:
        balance = money[order.id].balance_kurus
        if balance <= 0:
            continue
        customer = session.get(
            Customer, session.get(Vehicle, order.vehicle_id).customer_id
        )
        rows.append(
            OpenBalance(
                work_order_id=order.id,
                number=order.number,
                customer_id=customer.id,
                customer_name=customer.full_name,
                balance_kurus=balance,
                days=(today - order.closed_at.astimezone(ISTANBUL).date()).days,
            )
        )
    rows.sort(key=lambda row: (-row.balance_kurus, row.work_order_id))
    return rows


def dashboard(
    session: Session, clock: Clock, actor: Actor, start: date, end: date
) -> Dashboard:
    """S12 ve S12m: seçilen aralığın sayıları ve bugünün durumu (FR-20)."""
    require(actor, Action.VIEW_REPORTS)
    if end < start or (end - start).days >= MAX_DAYS:
        raise ValidationError(RANGE_INVALID, field="start")
    now = clock.now()
    slips = _slips(session, start, end)
    length = end - start + timedelta(days=1)
    previous = _slips(session, start - length, start - timedelta(days=1))
    approved, deferred = _decisions(session, start, end)
    orders = _open_orders(session)
    late = _late_jobs(session, orders, now)
    balances = _open_balances(session, now.astimezone(ISTANBUL).date())
    return Dashboard(
        start=start,
        end=end,
        revenue_kurus=sum(slip.total_kurus for slip in slips),
        delivered_count=len(slips),
        previous_revenue_kurus=sum(slip.total_kurus for slip in previous),
        open_count=len(orders),
        late_count=len(late),
        average_delivery_minutes=_average_minutes(session, slips),
        approved_lines=approved,
        deferred_lines=deferred,
        approval_percent=_percent(approved, approved + deferred),
        receivable_kurus=sum(row.balance_kurus for row in balances),
        daily=_daily(slips, start, end),
        technicians=_technicians(session, orders),
        late_jobs=late,
        open_balances=balances,
    )
