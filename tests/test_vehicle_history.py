"""Araç kartı ekleri (UC-02, FR-26, BR-04, BR-16, ADR-014): plaka ve sahip
değişikliği, geçmişler ve "Yeni teklife ekle". Veriler sentetiktir.
"""

from datetime import timedelta

import pytest
from factories import make_line, make_staff, make_vehicle, make_work_order
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_findings import put_in
from test_intake import intake

from servisflow.repository.codes import ApprovalStatus, CustomerKind, Role
from servisflow.repository.models import LineItem
from servisflow.services import vehicles, workorders
from servisflow.services.access import Actor
from servisflow.services.errors import (
    ConflictError,
    DuplicateError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.vehicles import NewCustomer
from servisflow.services.workflow import Status

pytestmark = pytest.mark.req("FR-26")


@pytest.fixture
def advisor(session):
    return Actor(make_staff(session, Role.ADVISOR).id, Role.ADVISOR)


@pytest.fixture
def vehicle(session, clock):
    return make_vehicle(session, clock)


def history(session, advisor, vehicle):
    return vehicles.vehicle_history(session, advisor, vehicle.id)


# --- Plaka (BR-04) ---


def test_plaka_degisince_eski_plaka_baslangic_ve_bitisle_kalir(
    session, clock, advisor, vehicle
):
    old = vehicles.format_plate(vehicle.plate_normalized)
    created = vehicle.created_at
    clock.advance(timedelta(days=30))
    vehicles.change_plate(session, clock, advisor, vehicle.id, "06 trk 245", False)
    plates = history(session, advisor, vehicle).plates
    assert [(p.plate, p.ended_at is None) for p in plates] == [
        ("06 TRK 245", True),
        (old, False),
    ]
    assert plates[1].started_at == created and plates[1].ended_at == clock.now()
    assert plates[0].started_at == clock.now()
    found = vehicles.search(session, advisor, "06TRK245").hits
    assert [hit.vehicle.id for hit in found] == [vehicle.id]


@pytest.mark.req("BR-04")
def test_yeni_plaka_tekildir_ve_bicimi_denetlenir(session, clock, advisor, vehicle):
    other = make_vehicle(session, clock)
    with pytest.raises(DuplicateError) as error:
        vehicles.change_plate(
            session, clock, advisor, vehicle.id, other.plate_normalized, False
        )
    assert error.value.existing_id == other.id
    with pytest.raises(ValidationError) as error:
        vehicles.change_plate(session, clock, advisor, vehicle.id, "00 A 1", False)
    assert error.value.field == "plate"
    assert history(session, advisor, vehicle).plates[1:] == []


def test_ayni_plaka_gecmis_yazmaz(session, clock, advisor, vehicle):
    vehicles.change_plate(
        session, clock, advisor, vehicle.id, vehicle.plate_normalized, False
    )
    assert len(history(session, advisor, vehicle).plates) == 1


# --- Sahip ---


def test_sahip_degisir_eski_sahip_gecmiste(session, clock, advisor, vehicle):
    first = vehicle.customer_id
    other = make_vehicle(session, clock)
    vehicles.change_owner(session, clock, advisor, vehicle.id, other.customer_id)
    clock.advance(timedelta(days=1))
    new = NewCustomer("Deneme Yeni Sahip", "5551112233", CustomerKind.PERSON, True)
    vehicles.change_owner(session, clock, advisor, vehicle.id, new)
    owners = history(session, advisor, vehicle).owners
    assert [owner.full_name for owner in owners][0] == "Deneme Yeni Sahip"
    assert [owner.customer_id for owner in owners[1:]] == [other.customer_id, first]
    assert owners[0].ended_at is None and owners[1].ended_at == clock.now()


@pytest.mark.req("BR-16")
@pytest.mark.parametrize("table", ["plate_record", "ownership"])
def test_gecmis_kayitlari_silinmez(session, clock, advisor, vehicle, table):
    other = make_vehicle(session, clock)
    vehicles.change_plate(session, clock, advisor, vehicle.id, "06 trk 245", False)
    vehicles.change_owner(session, clock, advisor, vehicle.id, other.customer_id)
    with pytest.raises(DatabaseError, match="immutable"):
        session.execute(text(f"DELETE FROM {table}"))


def test_km_gecmisi_kabul_okumalarindan(session, clock, advisor, vehicle):
    order = intake(session, clock, advisor, vehicle.id)
    readings = history(session, advisor, vehicle).readings
    assert [(r.km, r.source, r.work_order_number) for r in readings] == [
        (84_260, "intake", order.number)
    ]


# --- Yeni teklife ekle ---


def test_ertelenen_kalem_acik_is_emrine_onerildi_kopyalanir(
    session, clock, advisor, vehicle
):
    old = intake(session, clock, advisor, vehicle.id)
    deferred = make_line(session, clock, old, ApprovalStatus.DEFERRED)
    put_in(session, old, Status.DELIVERED)
    with pytest.raises(ConflictError, match="açık iş emri yok"):
        workorders.copy_deferred_line(session, clock, advisor, deferred.id)
    new = intake(session, clock, advisor, vehicle.id, km_in=90_000)
    copied = workorders.copy_deferred_line(session, clock, advisor, deferred.id)
    assert (copied.work_order_id, copied.approval_status) == (new.id, "proposed")
    assert copied.description == deferred.description
    assert session.get(LineItem, deferred.id).approval_status == "deferred"


def test_ertelenmemis_kalem_kopyalanmaz(session, clock, advisor):
    order = make_work_order(session, clock)
    line = make_line(session, clock, order, ApprovalStatus.APPROVED)
    with pytest.raises(ConflictError):
        workorders.copy_deferred_line(session, clock, advisor, line.id)


def test_teknisyen_plaka_degistiremez(session, clock, vehicle):
    tech = Actor(make_staff(session, Role.TECHNICIAN).id, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        vehicles.change_plate(session, clock, tech, vehicle.id, "06 trk 245", False)


# --- API ---


def test_api_plaka_ve_sahip(factory, clock):  # noqa: F811
    with factory.begin() as session:
        vehicle_id = make_vehicle(session, clock).id
        other_customer = make_vehicle(session, clock).customer_id
    desk = client_for(factory, clock, "danisman")
    response = desk.put(
        f"/api/vehicles/{vehicle_id}/plate", json={"plate": "06 TRK 245"}
    )
    assert response.status_code == 200
    assert [p["plate"] for p in response.json()["plates"]][0] == "06 TRK 245"
    owner = desk.put(
        f"/api/vehicles/{vehicle_id}/owner",
        json={"owner": {"customer_id": other_customer}},
    )
    assert owner.json()["owners"][0]["customer_id"] == other_customer
    bad = desk.put(f"/api/vehicles/{vehicle_id}/plate", json={"plate": "x"})
    assert bad.status_code == 400 and bad.json()["field"] == "plate"
