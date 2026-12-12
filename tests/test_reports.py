"""Raporlar ve yönetici panosu (UC-10; FR-20; BR-15, BR-27).

Senaryo cirosu (fiş toplamı), ertelenen ve teslim edilmemiş işin ciroya
girmemesi, İstanbul ve UTC günü farklı teslim, onay oranı (%50 ve "—"),
ortalama teslim süresi, geciken iş, teknisyen yükü, açık bakiye ve rol
denetimi. Saat 22.10.2026 10:00 İstanbul'dur. Veriler sentetiktir.
"""

from datetime import date, datetime, timedelta, timezone

import pytest
from factories import make_line, make_staff, make_work_order
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_approvals import _status
from test_delivery import Ready

from servisflow.repository.codes import ApprovalStatus, LineKind, Role
from servisflow.repository.models import Approval, ServiceSlip
from servisflow.services import payments, reports
from servisflow.services.access import Actor
from servisflow.services.errors import PermissionDeniedError, ValidationError
from servisflow.services.workorders import line_amounts

pytestmark = pytest.mark.req("FR-20")

TODAY = date(2026, 10, 22)


@pytest.fixture
def manager(session):
    return Actor(make_staff(session, Role.MANAGER).id, Role.MANAGER)


def report(session, clock, manager, start=TODAY, end=TODAY):
    return reports.dashboard(session, clock, manager, start, end)


def delivered(session, clock):
    ready = Ready(session, clock)
    ready.close()
    return ready


# --- Ciro (BR-27) ---


@pytest.mark.req("BR-27")
def test_ciro_teslim_gununde_fis_toplami_ertelenen_ve_acik_is_girmez(
    session, clock, manager
):
    done = delivered(session, clock)
    make_work_order(session, clock)  # teslim edilmemiş
    slip = session.query(ServiceSlip).one()
    view = report(session, clock, manager)
    assert view.revenue_kurus == slip.total_kurus
    assert view.delivered_count == 1
    assert [day.total_kurus for day in view.daily] == [slip.total_kurus]
    # Fiş yalnız onaylı kalemlerin toplamıdır; ertelenen arka balata girmez.
    approved = done.labor, done.part
    assert slip.total_kurus == sum(line_amounts(line).total_kurus for line in approved)
    tomorrow = TODAY + timedelta(days=1)
    assert report(session, clock, manager, tomorrow, tomorrow).revenue_kurus == 0


@pytest.mark.req("BR-15")
def test_ciro_istanbul_gunune_yazilir(session, clock, manager):
    # 23.10.2026 00:30 İstanbul = 22.10.2026 21:30 UTC.
    clock.advance(timedelta(hours=14, minutes=30))
    delivered(session, clock)
    assert clock.now() == datetime(2026, 10, 22, 21, 30, tzinfo=timezone.utc)
    next_day = TODAY + timedelta(days=1)
    assert report(session, clock, manager).revenue_kurus == 0
    assert report(session, clock, manager, next_day, next_day).revenue_kurus > 0


def test_onceki_donem_cirosu_ayni_uzunlukta(session, clock, manager):
    delivered(session, clock)
    tomorrow = TODAY + timedelta(days=1)
    view = report(session, clock, manager, tomorrow, tomorrow)
    assert view.revenue_kurus == 0
    assert view.previous_revenue_kurus == session.query(ServiceSlip).one().total_kurus


def test_ortalama_teslim_suresi_kabulden_teslime(session, clock, manager):
    ready = Ready(session, clock)
    clock.advance(timedelta(hours=3))
    ready.close()
    assert report(session, clock, manager).average_delivery_minutes == 180
    empty = report(session, clock, manager, TODAY - timedelta(days=3))
    assert empty.average_delivery_minutes == 180
    assert (
        report(session, clock, manager, date(2026, 1, 1), date(2026, 1, 1))
    ).average_delivery_minutes is None


# --- Onay oranı (BR-27, UC-10 3a) ---


def decide(session, clock, order, *statuses):
    approval = Approval(
        work_order_id=order.id,
        channel="phone",
        approver_name="Deneme Müşteri",
        declaration_accepted=False,
        approved_total_kurus=0,
        recorded_by_id=order.advisor_id,
        decided_at=clock.now(),
    )
    session.add(approval)
    session.flush()
    for status in statuses:
        line = make_line(session, clock, order, status)
        line.approval_id = approval.id
        line.approval_channel = "phone" if status == ApprovalStatus.APPROVED else None
    session.flush()


@pytest.mark.req("BR-27")
def test_onay_orani_bir_onay_bir_ertelemede_yuzde_elli(session, clock, manager):
    order = make_work_order(session, clock)
    decide(session, clock, order, ApprovalStatus.APPROVED, ApprovalStatus.DEFERRED)
    make_line(session, clock, order, ApprovalStatus.APPROVED)  # kabulde onaylı
    view = report(session, clock, manager)
    assert (view.approved_lines, view.deferred_lines) == (1, 1)
    assert view.approval_percent == 50


def test_karar_yoksa_onay_orani_yok(session, clock, manager):
    make_line(session, clock, make_work_order(session, clock), ApprovalStatus.APPROVED)
    assert report(session, clock, manager).approval_percent is None


def test_onay_orani_yuvarlanir(session, clock, manager):
    order = make_work_order(session, clock)
    decide(
        session,
        clock,
        order,
        ApprovalStatus.APPROVED,
        ApprovalStatus.APPROVED,
        ApprovalStatus.DEFERRED,
    )
    assert report(session, clock, manager).approval_percent == 67


# --- Bugünün durumu ---


def test_acik_geciken_is_ve_teknisyen_yuku(session, clock, manager):
    tech = make_staff(session, Role.TECHNICIAN)
    late = make_work_order(session, clock, technician=tech)
    late.promised_at = clock.now() - timedelta(minutes=90)
    on_time = make_work_order(session, clock, technician=tech)
    on_time.promised_at = clock.now() + timedelta(hours=2)
    labor = make_line(session, clock, on_time, ApprovalStatus.APPROVED)
    labor.kind, labor.unit, labor.quantity_x100 = LineKind.LABOR, "saat", 150
    unassigned = make_work_order(session, clock)
    _status(session, unassigned, "cancelled")
    make_work_order(session, clock)
    session.flush()
    view = report(session, clock, manager)
    assert (view.open_count, view.late_count) == (3, 1)
    assert [(job.number, job.late_minutes) for job in view.late_jobs] == [
        (late.number, 90)
    ]
    loads = {row.name: (row.open_jobs, row.labor_x100) for row in view.technicians}
    assert loads[tech.full_name] == (2, 150)
    assert loads[None] == (1, 0)
    assert view.technicians[-1].name is None


@pytest.mark.req("BR-27")
def test_acik_bakiye_yalniz_teslim_edilmisin_pozitif_bakiyesi(session, clock, manager):
    done = delivered(session, clock)
    total = session.query(ServiceSlip).one().total_kurus
    make_work_order(session, clock)  # açık iş emrinin bakiyesi sayılmaz
    clock.advance(timedelta(days=3))
    view = report(session, clock, manager)
    assert view.receivable_kurus == total
    (row,) = view.open_balances
    assert (row.work_order_id, row.balance_kurus, row.days) == (
        done.order.id,
        total,
        3,
    )
    payments.record_payment(
        session, clock, done.actor, done.order.id, "cash", total, None
    )
    assert report(session, clock, manager).open_balances == []


# --- Erişim ve aralık ---


def test_danisman_ve_teknisyen_raporu_acamaz(session, clock):
    for role in (Role.ADVISOR, Role.TECHNICIAN):
        actor = Actor(make_staff(session, role).id, role)
        with pytest.raises(PermissionDeniedError):
            report(session, clock, actor)


def test_gecersiz_aralik(session, clock, manager):
    with pytest.raises(ValidationError):
        report(session, clock, manager, TODAY, TODAY - timedelta(days=1))
    with pytest.raises(ValidationError):
        report(session, clock, manager, TODAY, TODAY + timedelta(days=366))


def test_api_yonetici_acar_danisman_403(factory, clock):  # noqa: F811
    params = {"start": "2026-10-19", "end": "2026-10-25"}
    manager = client_for(factory, clock, "yonetici")
    response = manager.get("/api/reports/dashboard", params=params)
    assert response.status_code == 200
    body = response.json()
    assert len(body["daily"]) == 7 and body["approval_percent"] is None
    advisor = client_for(factory, clock, "danisman")
    assert advisor.get("/api/reports/dashboard", params=params).status_code == 403
    bad = manager.get(
        "/api/reports/dashboard", params={"start": "2026-10-25", "end": "2026-10-19"}
    )
    assert bad.status_code == 400
