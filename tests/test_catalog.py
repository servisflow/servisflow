"""Hazır paketler ve kontrol maddeleri (UC-12; FR-23; BR-02, BR-09, BR-25).

Paketin ayrı kalemlere açılması ve onay kuralı, paket değişince eski
kalemler, pasif paket, kalem sınırları, kontrol maddesi ve hazır notlar,
pasif maddenin bulguda seçilememesi, rol denetimi. Veriler sentetiktir.
"""

from decimal import Decimal

import pytest
from factories import make_staff, make_work_order
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_findings import jpeg, put_in

from servisflow.repository.codes import ApprovalStatus, LineKind, Role
from servisflow.repository.models import LineItem
from servisflow.services import catalog, findings
from servisflow.services.access import Actor
from servisflow.services.errors import (
    ConflictError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.workflow import Status
from servisflow.services.workorders import LineInput

pytestmark = pytest.mark.req("FR-23")

LINES = [
    LineInput(
        LineKind.LABOR, "Periyodik bakım işçiliği", Decimal(1), Decimal(1500), 20
    ),
    LineInput(LineKind.PART, "Motor yağı 5W-30", Decimal(4), Decimal(160), 20, "lt"),
    LineInput(LineKind.PART, "Yağ filtresi", Decimal(1), Decimal(180), 20, "adet"),
]


@pytest.fixture
def manager(session):
    return Actor(make_staff(session, Role.MANAGER).id, Role.MANAGER)


@pytest.fixture
def advisor(session):
    return Actor(make_staff(session, Role.ADVISOR).id, Role.ADVISOR)


@pytest.fixture
def package(session, clock, manager):
    return catalog.save_package(
        session, clock, manager, None, "Periyodik bakım · benzinli", LINES
    )


def lines_of(session, work_order):
    return list(
        session.query(LineItem)
        .filter_by(work_order_id=work_order.id)
        .order_by(LineItem.id)
    )


# --- Paket iş emrinde (BR-25, BR-09) ---


@pytest.mark.req("BR-25")
def test_uc_kalemli_paket_acik_is_emrine_uc_onayli_kalem(
    session, clock, advisor, package
):
    order = make_work_order(session, clock)
    catalog.add_package_to_work_order(session, clock, advisor, order.id, package.id)
    lines = lines_of(session, order)
    assert [line.description for line in lines] == [
        "Periyodik bakım işçiliği",
        "Motor yağı 5W-30",
        "Yağ filtresi",
    ]
    assert {(line.approval_status, line.approval_channel) for line in lines} == {
        (ApprovalStatus.APPROVED, "in_person")
    }
    assert [line.quantity_x100 for line in lines] == [100, 400, 100]
    assert lines[0].unit == "saat"


@pytest.mark.req("BR-09")
def test_teshisteki_is_emrine_onerildi_kalem(session, clock, advisor, package):
    order = make_work_order(session, clock)
    put_in(session, order, Status.DIAGNOSIS)
    catalog.add_package_to_work_order(session, clock, advisor, order.id, package.id)
    assert {line.approval_status for line in lines_of(session, order)} == {
        ApprovalStatus.PROPOSED
    }


@pytest.mark.req("BR-25")
def test_paket_degisince_eklenmis_kalemler_degismez(
    session, clock, manager, advisor, package
):
    order = make_work_order(session, clock)
    catalog.add_package_to_work_order(session, clock, advisor, order.id, package.id)
    before = [
        (line.description, line.unit_price_kurus) for line in lines_of(session, order)
    ]
    catalog.save_package(
        session,
        clock,
        manager,
        package.id,
        "Periyodik bakım",
        [
            LineInput(
                LineKind.PART, "Hava filtresi", Decimal(1), Decimal(100), 20, "adet"
            )
        ],
    )
    after = [
        (line.description, line.unit_price_kurus) for line in lines_of(session, order)
    ]
    assert after == before
    (view,) = catalog.list_packages(session, advisor)
    assert [line.description for line in view.lines] == ["Hava filtresi"]


def test_pasif_paket_eklenmez_ve_listede_yok(session, clock, manager, advisor, package):
    catalog.set_package_active(session, clock, manager, package.id, False)
    assert catalog.list_packages(session, advisor) == []
    assert len(catalog.list_packages(session, manager, include_inactive=True)) == 1
    order = make_work_order(session, clock)
    with pytest.raises(ConflictError):
        catalog.add_package_to_work_order(session, clock, advisor, order.id, package.id)


def test_kapanmis_is_emrine_paket_eklenmez(session, clock, advisor, package):
    order = make_work_order(session, clock)
    put_in(session, order, Status.READY)
    with pytest.raises(ConflictError):
        catalog.add_package_to_work_order(session, clock, advisor, order.id, package.id)


def test_paket_toplami_kdv_dahil(session, advisor, package):
    (view,) = catalog.list_packages(session, advisor)
    # (1.500 + 4 × 160 + 180) × 1,20 = 2.784,00 TL
    assert view.total_kurus == 278_400


# --- Paket tanımı (BR-02) ---


@pytest.mark.req("BR-02")
def test_sinir_disi_kalem_alan_hatasi_sirasiyla(session, clock, manager):
    bad = [
        LINES[0],
        LineInput(LineKind.PART, "Parça", Decimal(1), Decimal(2_000_000), 20, "adet"),
    ]
    with pytest.raises(ValidationError) as error:
        catalog.save_package(session, clock, manager, None, "Paket", bad)
    assert error.value.field == "lines.1.unit_price_try"


@pytest.mark.parametrize("lines, field", [([], "lines"), (LINES * 7, "lines")])
def test_kalemsiz_ve_cok_kalemli_paket_reddedilir(
    session, clock, manager, lines, field
):
    with pytest.raises(ValidationError) as error:
        catalog.save_package(session, clock, manager, None, "Paket", lines)
    assert error.value.field == field


def test_danisman_paket_tanimini_degistiremez(session, clock, advisor):
    with pytest.raises(PermissionDeniedError):
        catalog.save_package(session, clock, advisor, None, "Paket", LINES)


def test_teknisyen_paket_goremez(session):
    tech = Actor(make_staff(session, Role.TECHNICIAN).id, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        catalog.list_packages(session, tech)


# --- Kontrol maddeleri ---


def test_kontrol_maddesi_ve_hazir_notlar(session, manager):
    item = catalog.save_check_item(
        session,
        manager,
        None,
        "Fren balataları ve diskler",
        ["Balata 3 mm", "", "  Disk çizik "],
    )
    (view,) = catalog.list_check_items(session, manager)
    assert view.id == item.id
    assert view.notes == ["Balata 3 mm", "Disk çizik"]


def test_pasif_madde_bulguda_secilemez_eski_bulgu_adini_korur(session, clock, manager):
    tech_staff = make_staff(session, Role.TECHNICIAN)
    tech = Actor(tech_staff.id, Role.TECHNICIAN)
    order = make_work_order(session, clock, technician=tech_staff)
    put_in(session, order, Status.DIAGNOSIS)
    item = catalog.save_check_item(session, manager, None, "Akü ve şarj", [])
    findings.add_finding(
        session, clock, tech, order.id, "ok", None, [], check_item_id=item.id
    )
    catalog.save_check_item(session, manager, item.id, "Akü ve şarj", [], active=False)
    assert catalog.list_check_items(session, tech) == []
    with pytest.raises(ValidationError) as error:
        findings.add_finding(
            session,
            clock,
            tech,
            order.id,
            "urgent",
            "Akü zayıf",
            [jpeg()],
            check_item_id=item.id,
        )
    assert error.value.field == "check_item_id"
    (view,) = findings.finding_views(session, order.id)
    assert view.check_item_name == "Akü ve şarj"


# --- API ---


def test_api_roller(factory, clock):  # noqa: F811
    manager = client_for(factory, clock, "yonetici")
    advisor = client_for(factory, clock, "danisman")
    tech = client_for(factory, clock, "usta")
    body = {
        "name": "Ön fren balatası",
        "lines": [
            {
                "kind": "part",
                "description": "Ön balata takımı",
                "quantity": "1",
                "unit": "takım",
                "unit_price_try": "2400",
                "vat_rate": 20,
            }
        ],
    }
    created = manager.post("/api/packages", json=body)
    assert created.status_code == 201
    assert created.json()["total_kurus"] == 288_000
    assert advisor.post("/api/packages", json=body).status_code == 403
    assert advisor.get("/api/packages").status_code == 200
    assert tech.get("/api/packages").status_code == 403
    item = manager.post("/api/check-items", json={"name": "Fren", "notes": ["Ses var"]})
    assert item.status_code == 201
    assert tech.get("/api/check-items").json()[0]["notes"] == ["Ses var"]
    assert tech.post("/api/check-items", json={"name": "X"}).status_code == 403
