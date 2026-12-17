"""Rapor yolları (UC-10, FR-20, BR-27). Yalnız servis sahibi; yetkiyi servis
fonksiyonu ilk iş denetler."""

from datetime import date, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from servisflow.api.deps import ClockDep, CurrentActor, DbSession
from servisflow.services import reports
from servisflow.services.workflow import Status

router = APIRouter(prefix="/api/reports", tags=["reports"])


class DayRevenueOut(BaseModel):
    day: date
    total_kurus: int


class TechnicianLoadOut(BaseModel):
    name: str | None
    open_jobs: int
    labor_x100: int


class LateJobOut(BaseModel):
    work_order_id: int
    number: str
    plate: str
    plate_foreign: bool
    status: Status
    promised_at: datetime
    late_minutes: int


class OpenBalanceOut(BaseModel):
    work_order_id: int
    number: str
    customer_id: int
    customer_name: str
    balance_kurus: int
    days: int


class DashboardOut(BaseModel):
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
    daily: list[DayRevenueOut]
    technicians: list[TechnicianLoadOut]
    late_jobs: list[LateJobOut]
    open_balances: list[OpenBalanceOut]


@router.get("/dashboard")
def dashboard(
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    start: date,
    end: date,
) -> DashboardOut:
    view = reports.dashboard(session, clock, actor, start, end)
    return DashboardOut(
        **vars(view)
        | {
            "daily": [DayRevenueOut(**vars(row)) for row in view.daily],
            "technicians": [TechnicianLoadOut(**vars(r)) for r in view.technicians],
            "late_jobs": [LateJobOut(**vars(row)) for row in view.late_jobs],
            "open_balances": [OpenBalanceOut(**vars(r)) for r in view.open_balances],
        }
    )
