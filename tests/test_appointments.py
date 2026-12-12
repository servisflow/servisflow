"""Randevu takvimi (UC-08; FR-16; BR-15, BR-16, BR-19).

Dilim sınırları (:00, :15, :30), geçmiş saat, gün sınırı (23:30), İstanbul
saati ile UTC, "Gecikti" sınırı, "Gelmedi"nin başlangıçtan önce reddi, aynı
gün ikinci randevu, kabule bağlama ve ikinci bağlama. Saat 22.10.2026 10:00
İstanbul'dur (`conftest.clock`). Kişiler ve araçlar sentetiktir.
"""

from datetime import date, datetime, timedelta, timezone

import pytest
from factories import make_staff, make_vehicle, make_work_order
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_intake import intake

from servisflow.repository.codes import AppointmentStatus, CustomerKind, Role
from servisflow.repository.models import Appointment, Customer, Intake, Vehicle
from servisflow.services import appointments
from servisflow.services.access import Actor
from servisflow.services.clock import ISTANBUL
from servisflow.services.workflow import Status, transition
from servisflow.services.errors import (
    ConflictError,
    DuplicateError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)

pytestmark = pytest.mark.req("FR-16")

TODAY = date(2026, 10, 22)


def at(hour, minute=0, day=TODAY):
    return datetime(day.year, day.month, day.day, hour, minute)


@pytest.fixture
def advisor(session):
    return Actor(make_staff(session, Role.ADVISOR).id, Role.ADVISOR)


@pytest.fixture
def vehicle(session, clock):
    return make_vehicle(session, clock)


def book(session, clock, advisor, vehicle, starts_at=None, note="Klima gazı"):
    return appointments.create_appointment(
        session, clock, advisor, vehicle.id, starts_at or at(11), note
    )


# --- Dilim ve zaman (BR-19, BR-15) -----------------------------------------------


@pytest.mark.req("BR-19")
@pytest.mark.parametrize(
    "starts_at, ok",
    [
        (at(10, 30), True),
        (at(11, 0), True),
        (at(10, 15), False),
        (at(11, 0).replace(second=1), False),
        (at(9, 30), False),  # geçmiş
        (at(23, 30), True),  # gün sınırı
    ],
)
def test_baslangic_iki_dilimden_biri_ve_gecmiste_degil(
    session, clock, advisor, vehicle, starts_at, ok
):
    if ok:
        assert book(session, clock, advisor, vehicle, starts_at).id
        return
    with pytest.raises(ValidationError) as error:
        book(session, clock, advisor, vehicle, starts_at)
    assert error.value.field == "starts_at"


@pytest.mark.req("BR-15")
def test_saat_dilimsiz_zaman_istanbul_saatidir_utc_saklanir(
    session, clock, advisor, vehicle
):
    created = book(session, clock, advisor, vehicle, at(23, 30))
    session.expire_all()
    stored = session.get(Appointment, created.id).starts_at
    assert stored == datetime(2026, 10, 22, 20, 30, tzinfo=timezone.utc)
    utc_input = datetime(2026, 10, 23, 7, 0, tzinfo=timezone.utc)  # 10:00 İstanbul
    other = make_vehicle(session, clock)
    assert book(session, clock, advisor, other, utc_input).starts_at == utc_input


@pytest.mark.req("BR-19")
def test_23_30_randevusu_o_gunun_takviminde(session, clock, advisor, vehicle):
    book(session, clock, advisor, vehicle, at(23, 30))
    today = appointments.calendar(session, clock, advisor, TODAY, 1)
    tomorrow = appointments.calendar(session, clock, advisor, TODAY + timedelta(1), 1)
    assert [view.vehicle_id for view in today] == [vehicle.id]
    assert tomorrow == []


def test_bir_dilimde_birden_cok_randevu(session, clock, advisor, vehicle):
    book(session, clock, advisor, vehicle)
    book(session, clock, advisor, make_vehicle(session, clock))
    assert len(appointments.calendar(session, clock, advisor, TODAY, 1)) == 2


def test_ayni_arac_ayni_gun_ikinci_randevu_reddedilir(session, clock, advisor, vehicle):
    first = book(session, clock, advisor, vehicle)
    with pytest.raises(DuplicateError) as error:
        book(session, clock, advisor, vehicle, at(15))
    assert error.value.existing_id == first.id
    assert "22.10.2026 11:00" in str(error.value)
    assert book(session, clock, advisor, vehicle, at(9, day=TODAY + timedelta(1)))


def test_hafta_gorunumu_ve_gun_sayisi_siniri(session, clock, advisor, vehicle):
    book(session, clock, advisor, vehicle, at(9, day=TODAY + timedelta(6)))
    assert len(appointments.calendar(session, clock, advisor, TODAY, 7)) == 1
    assert appointments.calendar(session, clock, advisor, TODAY, 6) == []
    with pytest.raises(ValidationError):
        appointments.calendar(session, clock, advisor, TODAY, 8)


@pytest.mark.parametrize("note", ["", "   ", None])
def test_bos_talep_saklanmaz(session, clock, advisor, vehicle, note):
    assert book(session, clock, advisor, vehicle, note=note).note is None


def test_uzun_talep_alan_hatasi(session, clock, advisor, vehicle):
    with pytest.raises(ValidationError) as error:
        book(session, clock, advisor, vehicle, note="x" * 501)
    assert error.value.field == "note"


# --- Gecikti ve Gelmedi (BR-19) -----------------------------------------------------


@pytest.mark.req("BR-19")
def test_gecikti_siniri_baslangictan_bir_saniye_once_ve_sonra(
    session, clock, advisor, vehicle
):
    created = book(session, clock, advisor, vehicle, at(10, 30))
    clock.advance(timedelta(minutes=30) - timedelta(seconds=1))
    view = appointments.appointment_view(session, clock, advisor, created.id)
    assert view.late is False
    clock.advance(timedelta(seconds=2))
    view = appointments.appointment_view(session, clock, advisor, created.id)
    assert (view.late, view.status) == (True, AppointmentStatus.EXPECTED)


@pytest.mark.req("BR-19")
def test_gelmedi_yalniz_baslangictan_sonra(session, clock, advisor, vehicle):
    created = book(session, clock, advisor, vehicle, at(10, 30))
    with pytest.raises(ConflictError, match="önce"):
        appointments.mark_no_show(session, clock, advisor, created.id)
    clock.advance(timedelta(minutes=31))
    appointments.mark_no_show(session, clock, advisor, created.id)
    view = appointments.appointment_view(session, clock, advisor, created.id)
    assert (view.status, view.late) == (AppointmentStatus.NO_SHOW, False)


# --- Değiştirme ve silme (UC-08 2c, BR-16) -----------------------------------------


@pytest.mark.req("BR-16")
def test_baslamamis_randevu_degisir_ve_silinir(session, clock, advisor, vehicle):
    created = book(session, clock, advisor, vehicle)
    appointments.update_appointment(
        session, clock, advisor, created.id, at(14, 30), "Lastik değişimi"
    )
    assert (created.starts_at.astimezone(ISTANBUL).hour, created.note) == (
        14,
        "Lastik değişimi",
    )
    appointments.delete_appointment(session, advisor, created.id)
    with pytest.raises(NotFoundError):
        appointments.appointment_view(session, clock, advisor, created.id)


@pytest.mark.req("BR-16")
def test_gelen_ya_da_gelmeyen_randevu_degismez_ve_silinmez(
    session, clock, advisor, vehicle
):
    created = book(session, clock, advisor, vehicle)
    appointments.arrive(session, clock, advisor, created.id)
    with pytest.raises(ConflictError):
        appointments.delete_appointment(session, advisor, created.id)
    with pytest.raises(ConflictError):
        appointments.update_appointment(
            session, clock, advisor, created.id, at(15), None
        )


# --- Geldi · Kabul başlat (UC-08 4–5, 4c) ------------------------------------------


def test_geldi_kabulu_randevuya_baglar(session, clock, advisor, vehicle):
    created = book(session, clock, advisor, vehicle)
    appointments.arrive(session, clock, advisor, created.id)
    work_order = intake(session, clock, advisor, vehicle.id, appointment_id=created.id)
    view = appointments.appointment_view(session, clock, advisor, created.id)
    assert view.status == AppointmentStatus.ARRIVED
    assert (view.work_order_id, view.work_order_number) == (
        work_order.id,
        work_order.number,
    )
    assert session.get(Intake, work_order.intake_id).appointment_id == created.id


def test_randevu_ikinci_kez_kabule_baglanamaz(session, clock, advisor, vehicle):
    created = book(session, clock, advisor, vehicle)
    work_order = intake(session, clock, advisor, vehicle.id, appointment_id=created.id)
    # İlk kabulden sonra randevu Geldi olur (arrive çağrılmadan da).
    assert session.get(Appointment, created.id).visit_status == "arrived"
    transition(session, clock, advisor, work_order.id, Status.CANCELLED, "Deneme")
    with pytest.raises(ConflictError):
        intake(session, clock, advisor, vehicle.id, appointment_id=created.id)
    with pytest.raises(ConflictError):
        appointments.arrive(session, clock, advisor, created.id)


def test_baska_aracin_randevusu_kabule_baglanmaz(session, clock, advisor, vehicle):
    other = book(session, clock, advisor, make_vehicle(session, clock))
    with pytest.raises(ValidationError) as error:
        intake(session, clock, advisor, vehicle.id, appointment_id=other.id)
    assert error.value.field == "appointment_id"


def test_acik_is_emri_varken_kabul_baslatilamaz(session, clock, advisor):
    order = make_work_order(session, clock)
    vehicle = session.get(Vehicle, order.vehicle_id)
    created = book(session, clock, advisor, vehicle)
    with pytest.raises(DuplicateError) as error:
        appointments.arrive(session, clock, advisor, created.id)
    assert error.value.existing_id == order.id
    assert session.get(Appointment, created.id).visit_status == "expected"


def test_hazir_mesaj_ve_whatsapp_baglantisi(session, clock, advisor, vehicle):
    created = book(session, clock, advisor, vehicle)
    view = appointments.appointment_view(session, clock, advisor, created.id)
    assert "22.10.2026 11:00" in view.message
    assert view.plate in view.message
    assert view.whatsapp_url.startswith("https://wa.me/90")
    assert view.phone_masked.startswith("0555 ***")


def test_teknisyen_randevu_ekleyemez(session, clock, vehicle):
    tech = Actor(make_staff(session, Role.TECHNICIAN).id, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        book(session, clock, tech, vehicle)


# --- API ----------------------------------------------------------------------------


@pytest.fixture
def desk(factory, clock):  # noqa: F811
    return client_for(factory, clock, "danisman")


@pytest.fixture
def api_vehicle(factory, clock):  # noqa: F811
    with factory.begin() as session:
        return make_vehicle(session, clock).id


def test_api_ekle_takvim_gelmedi_ve_sil(desk, clock, api_vehicle):
    body = {"vehicle_id": api_vehicle, "starts_at": "2026-10-22T10:30", "note": "Bakım"}
    created = desk.post("/api/appointments", json=body)
    assert created.status_code == 201
    item = created.json()
    assert (item["status"], item["late"]) == ("expected", False)
    assert item["starts_at"].startswith("2026-10-22T07:30")
    day = desk.get("/api/appointments", params={"start": "2026-10-22", "days": 1})
    assert [row["id"] for row in day.json()] == [item["id"]]
    early = desk.post(f"/api/appointments/{item['id']}/no-show")
    assert early.status_code == 409
    clock.advance(timedelta(hours=1))
    late = desk.get("/api/appointments", params={"start": "2026-10-22"}).json()
    assert late[0]["late"] is True
    no_show = desk.post(f"/api/appointments/{item['id']}/no-show")
    assert no_show.json()["status"] == "no_show"
    assert desk.delete(f"/api/appointments/{item['id']}").status_code == 409


def test_api_ceyrek_saat_alan_hatasi(desk, api_vehicle):
    body = {"vehicle_id": api_vehicle, "starts_at": "2026-10-22T10:15"}
    response = desk.post("/api/appointments", json=body)
    assert response.status_code == 400
    assert response.json()["field"] == "starts_at"


def test_api_geldi_randevuyu_geldi_yapar(desk, api_vehicle):
    body = {"vehicle_id": api_vehicle, "starts_at": "2026-10-22T11:00"}
    item = desk.post("/api/appointments", json=body).json()
    arrived = desk.post(f"/api/appointments/{item['id']}/arrive")
    assert arrived.status_code == 200
    assert (arrived.json()["status"], arrived.json()["work_order_id"]) == (
        "arrived",
        None,
    )


def test_api_teknisyen_randevu_yollarini_acamaz(factory, clock):  # noqa: F811
    tech = client_for(factory, clock, "usta")
    response = tech.get("/api/appointments", params={"start": "2026-10-22"})
    assert response.status_code == 403


def test_sirket_musterisine_unvaniyla_hitap_edilir(session, clock, advisor):
    vehicle = make_vehicle(session, clock)
    customer = session.get(Customer, vehicle.customer_id)
    customer.kind, customer.full_name = CustomerKind.COMPANY, "Örnek Lojistik Ltd."
    created = book(session, clock, advisor, vehicle)
    view = appointments.appointment_view(session, clock, advisor, created.id)
    assert view.message.startswith("Merhaba Örnek Lojistik Ltd.,")
