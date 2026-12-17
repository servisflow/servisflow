"""Listeler ve müşteri kartı (UC-11; FR-21, FR-22; BR-06, BR-17).

Teslim edilmiş ve iptal edilmiş iş emirleri listede; süzgeçler; sayfa
sınırları; müşteri bakiyesi iş emri bakiyelerinin toplamıdır; izin geçmişi.
Kişiler, plakalar ve tutarlar sentetiktir.
"""

from datetime import date, timedelta

import pytest
from factories import make_line, make_staff, make_work_order
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_approvals import _status

from servisflow.repository.codes import PaymentStatus, Role
from servisflow.repository.models import ConsentChange, Staff, Vehicle
from servisflow.services import lists, payments
from servisflow.services.access import Actor
from servisflow.services.errors import PermissionDeniedError, ValidationError
from servisflow.services.workflow import Status

pytestmark = pytest.mark.req("FR-21")


@pytest.fixture
def desk(session):
    advisor = make_staff(session, Role.ADVISOR)
    return advisor, Actor(advisor.id, Role.ADVISOR)


def orders(session, clock, advisor, count):
    return [make_work_order(session, clock, advisor) for _ in range(count)]


def test_teslim_edilmis_ve_iptal_edilmis_is_emri_listede(session, clock, desk):
    advisor, actor = desk
    open_, delivered, cancelled = orders(session, clock, advisor, 3)
    _status(session, delivered, "delivered")
    _status(session, cancelled, "cancelled")
    page = lists.work_order_list(session, actor)
    assert page.total == 3
    assert {row.work_order.id for row in page.rows} == {
        open_.id,
        delivered.id,
        cancelled.id,
    }
    only = lists.work_order_list(session, actor, status=Status.CANCELLED)
    assert [row.work_order.id for row in only.rows] == [cancelled.id]


@pytest.mark.parametrize(("page", "size"), [(1, 20), (2, 1), (3, 0)])
def test_sayfa_sinirlari(session, clock, desk, page, size):
    advisor, actor = desk
    orders(session, clock, advisor, 21)
    result = lists.work_order_list(session, actor, page=page)
    assert (result.total, len(result.rows)) == (21, size)


def test_gecersiz_sayfa_alan_hatasi(session, desk):
    _, actor = desk
    with pytest.raises(ValidationError) as error:
        lists.work_order_list(session, actor, page=0)
    assert error.value.field == "page"


def test_odeme_durumu_ve_tarih_suzgeci(session, clock, desk):
    advisor, actor = desk
    unpaid, partial = orders(session, clock, advisor, 2)
    for order in (unpaid, partial):
        make_line(session, clock, order, "approved")
    payments.record_payment(session, clock, actor, partial.id, "cash", 100_000)
    by_status = lists.work_order_list(session, actor, paid=PaymentStatus.PARTIAL)
    assert [row.work_order.id for row in by_status.rows] == [partial.id]
    assert by_status.rows[0].money.balance_kurus == 288_000 - 100_000
    today = clock.now().date()
    assert lists.work_order_list(session, actor, date_from=today).total == 2
    tomorrow = today + timedelta(days=1)
    assert lists.work_order_list(session, actor, date_from=tomorrow).total == 0
    assert lists.work_order_list(session, actor, date_to=date(2000, 1, 1)).total == 0


def test_plaka_ve_ad_ile_arama(session, clock, desk):
    advisor, actor = desk
    first, second = orders(session, clock, advisor, 2)
    plate = session.get(Vehicle, first.vehicle_id).plate_normalized
    found = lists.work_order_list(session, actor, q=plate.lower())
    assert [row.work_order.id for row in found.rows] == [first.id]
    vehicles = lists.vehicle_list(session, actor, q=plate)
    assert [row.vehicle.id for row in vehicles.rows] == [first.vehicle_id]
    assert vehicles.rows[0].open_order.id == first.id
    name = lists.customer_list(session, actor, q="deneme müşteri")
    assert name.total == 2


@pytest.mark.req("FR-22")
def test_musteri_bakiyesi_is_emri_bakiyelerinin_toplami(session, clock, desk):
    advisor, actor = desk
    first = make_work_order(session, clock, advisor)
    vehicle = session.get(Vehicle, first.vehicle_id)
    second = make_work_order(session, clock, advisor)
    # İkinci iş emrinin aracı da aynı müşterinin olur.
    session.get(Vehicle, second.vehicle_id).customer_id = vehicle.customer_id
    session.flush()
    for order in (first, second):
        make_line(session, clock, order, "approved")
    payments.record_payment(session, clock, actor, first.id, "cash", 88_000)
    session.flush()
    card = lists.customer_card(session, actor, vehicle.customer_id)
    assert len(card.vehicles) == 2
    assert {row.work_order.id for row in card.work_orders} == {first.id, second.id}
    assert card.balance_kurus == 2 * 288_000 - 88_000
    row = lists.customer_list(session, actor, q=card.customer.full_name).rows[0]
    assert (row.vehicle_count, row.open_orders, row.balance_kurus) == (
        2,
        2,
        card.balance_kurus,
    )


@pytest.mark.req("FR-22")
def test_izin_degisimi_zamaniyla_gecmise_yazilir(session, clock, desk):
    advisor, actor = desk
    order = make_work_order(session, clock, advisor)
    customer_id = session.get(Vehicle, order.vehicle_id).customer_id

    def update(contact, campaign, phone="0532 111 22 33"):
        return lists.update_customer(
            session,
            clock,
            actor,
            customer_id,
            full_name="  Elif   Örnek ",
            phone=phone,
            contact_consent=contact,
            campaign_consent=campaign,
        )

    customer = update(contact=False, campaign=True)
    assert (customer.full_name, customer.phone) == ("Elif Örnek", "5321112233")
    assert customer.contact_consent_at == clock.now()
    assert customer.campaign_consent_at == clock.now()
    update(contact=False, campaign=True)
    history = session.query(ConsentChange).filter_by(customer_id=customer_id).all()
    assert sorted((c.kind, c.value) for c in history) == [
        ("campaign", True),
        ("contact", False),
    ]
    with pytest.raises(ValidationError) as error:
        update(contact=False, campaign=True, phone="123")
    assert error.value.field == "phone"


def test_teknisyen_listeleri_acamaz(session):
    tech = make_staff(session, Role.TECHNICIAN)
    actor = Actor(tech.id, Role.TECHNICIAN)
    for call in (lists.work_order_list, lists.vehicle_list, lists.customer_list):
        with pytest.raises(PermissionDeniedError):
            call(session, actor)


# --- API ------------------------------------------------------------------------


def test_api_listeler_ve_musteri_karti(factory, clock):  # noqa: F811
    with factory.begin() as session:
        advisor = session.query(Staff).filter_by(username="danisman").one()
        order = make_work_order(session, clock, advisor)
        make_line(session, clock, order, "approved")
        customer_id = session.get(Vehicle, order.vehicle_id).customer_id
    desk = client_for(factory, clock, "danisman")
    rows = desk.get("/api/lists/work-orders?paid=unpaid").json()
    assert rows["total"] == 1
    assert rows["rows"][0]["money"]["balance_kurus"] == 288_000
    assert desk.get("/api/lists/vehicles").json()["total"] == 1
    customers = desk.get("/api/lists/customers").json()
    assert customers["rows"][0]["phone_masked"].startswith("0555")
    card = desk.get(f"/api/customers/{customer_id}")
    assert card.status_code == 200
    assert card.json()["balance_kurus"] == 288_000
    updated = desk.put(
        f"/api/customers/{customer_id}",
        json={
            "full_name": "Elif Örnek",
            "phone": "05321112233",
            "contact_consent": True,
            "campaign_consent": True,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["campaign_consent"] is True
    assert desk.get("/api/lists/work-orders?page=0").status_code == 400
    technician = client_for(factory, clock, "usta")
    assert technician.get("/api/lists/work-orders").status_code == 403
    assert technician.get(f"/api/customers/{customer_id}").status_code == 403
