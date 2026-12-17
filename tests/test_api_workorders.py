"""UC-04 API yolları: iş emri detayı, atama, plan, kalemler, durum, pano.

ADR-007 (hata gövdesi), ADR-009 (rol), ADR-010 (durum), ADR-016 (CSRF);
FR-06, FR-07, FR-08, BR-09, BR-10, BR-12, BR-15. Kişiler sentetiktir.
"""

from datetime import timedelta

import pytest
from factories import make_line, make_staff, make_work_order
from fastapi.testclient import TestClient
from sqlalchemy import update
from test_workflow import EXPECTED, STATUSES

from servisflow.api.app import build_app
from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.repository.models import ShopSettings, Staff, WorkOrder
from servisflow.services.access import Role
from servisflow.services.auth import hash_password

PAROLA = "dogru-parola-123"
PAROLA_OZETI = hash_password(PAROLA)
REASON = "Müşteri vazgeçti."
USERS = {"yonetici": Role.MANAGER, "danisman": Role.ADVISOR, "usta": Role.TECHNICIAN}
PART = {
    "kind": "part",
    "description": "Ön balata takımı",
    "quantity": "1",
    "unit": "takım",
    "unit_price_try": "2400",
    "vat_rate": 20,
}
LABOR = {
    "kind": "labor",
    "description": "Fren bakımı işçiliği",
    "quantity": "1",
    "unit_price_try": "1500",
    "vat_rate": 20,
}


@pytest.fixture
def factory(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'api.db'}")
    prepare_database(engine)
    factory = make_session_factory(engine)
    with factory.begin() as session:
        for username, role in USERS.items():
            make_staff(session, role, password_hash=PAROLA_OZETI).username = username
    yield factory
    engine.dispose()


def staff_id(factory, username):
    with factory() as session:
        return session.query(Staff.id).filter_by(username=username).scalar()


@pytest.fixture
def work_order_id(factory, clock):
    with factory.begin() as session:
        advisor = session.query(Staff).filter_by(username="danisman").one()
        return make_work_order(session, clock, advisor).id


def client_for(factory, clock, username):
    client = TestClient(build_app(factory, clock, None), base_url="https://testserver")
    response = client.post(
        "/api/auth/login", json={"username": username, "password": PAROLA}
    )
    assert response.status_code == 200
    client.headers["X-CSRF-Token"] = client.cookies["sf_csrf"]
    return client


@pytest.fixture
def advisor(factory, clock):
    return client_for(factory, clock, "danisman")


@pytest.fixture
def technician(factory, clock):
    return client_for(factory, clock, "usta")


def assign_body(factory, clock, needs_diagnosis=True):
    return {
        "technician_id": staff_id(factory, "usta"),
        "promised_at": (clock.now() + timedelta(hours=6)).isoformat(),
        "needs_diagnosis": needs_diagnosis,
    }


@pytest.mark.req("FR-06")
def test_kalemler_ve_toplam_fr06_ornegi(advisor, work_order_id):
    for body in (LABOR, PART):
        response = advisor.post(f"/api/work-orders/{work_order_id}/lines", json=body)
        assert response.status_code == 201
    detail = response.json()
    assert [line["approval_status"] for line in detail["lines"]] == ["approved"] * 2
    assert [line["approval_channel"] for line in detail["lines"]] == ["in_person"] * 2
    assert [line["unit"] for line in detail["lines"]] == ["saat", "takım"]
    assert detail["totals"]["approved"] == {
        "net_kurus": 390_000,
        "vat_kurus": 78_000,
        "total_kurus": 468_000,
    }
    again = advisor.get(f"/api/work-orders/{work_order_id}").json()
    assert again["totals"] == detail["totals"]


@pytest.mark.req("BR-02")
def test_sinir_disi_kalem_alan_hatasi_alir(advisor, work_order_id):
    body = {**PART, "unit_price_try": "1000001"}
    response = advisor.post(f"/api/work-orders/{work_order_id}/lines", json=body)
    assert response.status_code == 400
    assert response.json()["field"] == "unit_price_try"


@pytest.mark.req("FR-06")
def test_varsayilanlar_servis_ayarindan_gelir(factory, advisor, work_order_id):
    assert advisor.get(f"/api/work-orders/{work_order_id}").json()["defaults"] == {
        "hourly_rate_try": None,
        "vat_rate": None,
    }
    with factory.begin() as session:
        session.add(
            ShopSettings(
                name="Deneme Oto",
                phone="2125550000",
                address="Deneme Mah. 1",
                hourly_rate_kurus=150_000,
                default_vat_rate=20,
            )
        )
    defaults = advisor.get(f"/api/work-orders/{work_order_id}").json()["defaults"]
    assert defaults == {"hourly_rate_try": 1500, "vat_rate": 20}


@pytest.mark.req("BR-09")
def test_atama_sonrasi_kalem_onerilir_degisir_ve_silinir(
    factory, clock, advisor, work_order_id
):
    detail = advisor.post(
        f"/api/work-orders/{work_order_id}/assign", json=assign_body(factory, clock)
    ).json()
    assert detail["status"] == "diagnosis"
    assert detail["technician_name"]
    assert detail["history"][-1]["from_status"] == "open"
    assert detail["history"][-1]["staff_name"]

    detail = advisor.post(f"/api/work-orders/{work_order_id}/lines", json=PART).json()
    (line,) = detail["lines"]
    assert line["approval_status"] == "proposed"
    assert detail["totals"]["approved"]["total_kurus"] == 0
    assert detail["totals"]["proposed"]["total_kurus"] == 288_000

    response = advisor.put(
        f"/api/lines/{line['id']}", json={**PART, "unit_price_try": "1200"}
    )
    assert response.status_code == 200
    assert response.json()["totals"]["proposed"]["total_kurus"] == 144_000

    response = advisor.delete(f"/api/lines/{line['id']}")
    assert response.status_code == 200
    assert response.json()["lines"] == []


@pytest.mark.req("BR-10")
def test_onayli_kalem_degistirilemez(factory, clock, advisor, work_order_id):
    with factory.begin() as session:
        line_id = make_line(
            session, clock, session.get(WorkOrder, work_order_id), "approved"
        ).id
    response = advisor.put(f"/api/lines/{line_id}", json=PART)
    assert response.status_code == 409
    assert advisor.delete(f"/api/lines/{line_id}").status_code == 409


@pytest.mark.req("FR-06")
def test_plan_guncellenir(factory, clock, advisor, work_order_id):
    advisor.post(
        f"/api/work-orders/{work_order_id}/assign", json=assign_body(factory, clock)
    )
    later = clock.now() + timedelta(days=1)
    response = advisor.put(
        f"/api/work-orders/{work_order_id}/schedule",
        json={
            "technician_id": staff_id(factory, "usta"),
            "promised_at": later.isoformat(),
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "diagnosis"
    assert response.json()["promised_at"].startswith("2026-10-23T07:00:00")


@pytest.mark.req("FR-06")
def test_utcye_cevrilemeyen_soz_zamani_alan_hatasi_alir(
    factory, clock, advisor, work_order_id
):
    """9999-12-31 23:59 (UTC-5) UTC'de 10000 yılına düşer; saklanamaz."""
    far = "9999-12-31T23:59:59-05:00"
    path = f"/api/work-orders/{work_order_id}"
    response = advisor.post(
        f"{path}/assign", json={**assign_body(factory, clock), "promised_at": far}
    )
    assert response.status_code == 400
    assert response.json()["field"] == "promised_at"

    advisor.post(f"{path}/assign", json=assign_body(factory, clock))
    plan = {"technician_id": staff_id(factory, "usta"), "promised_at": far}
    response = advisor.put(f"{path}/schedule", json=plan)
    assert response.status_code == 400
    assert response.json()["field"] == "promised_at"


@pytest.mark.req("BR-12")
def test_iptal_gerekcesiz_reddedilir_gerekceyle_gecmise_yazilir(advisor, work_order_id):
    path = f"/api/work-orders/{work_order_id}/transitions"
    assert advisor.post(path, json={"to_status": "cancelled"}).status_code == 400
    detail = advisor.post(
        path, json={"to_status": "cancelled", "reason": REASON}
    ).json()
    assert (detail["status"], detail["cancel_reason"]) == ("cancelled", REASON)
    assert detail["history"][-1]["reason"] == REASON
    assert detail["transitions"] == []


@pytest.mark.req("BR-12")
def test_nul_iceren_iptal_gerekcesi_400_alir(advisor, work_order_id):
    path = f"/api/work-orders/{work_order_id}/transitions"
    response = advisor.post(path, json={"to_status": "cancelled", "reason": "\x00"})
    assert response.status_code == 400
    assert advisor.get(f"/api/work-orders/{work_order_id}").json()["status"] == "open"


@pytest.mark.req("FR-08")
def test_pano_kartlari_ve_teslim_edilen_panodan_cikar(
    factory, clock, advisor, work_order_id
):
    advisor.post(
        f"/api/work-orders/{work_order_id}/assign", json=assign_body(factory, clock)
    )
    columns = advisor.get("/api/board").json()["columns"]
    assert [c["status"] for c in columns] == [
        "open",
        "diagnosis",
        "awaiting_approval",
        "in_progress",
        "awaiting_parts",
        "ready",
    ]
    (card,) = columns[1]["cards"]
    assert card["work_order_id"] == work_order_id
    assert card["plate"].startswith("34 TST")
    assert card["late"] is False

    advisor.post(
        f"/api/work-orders/{work_order_id}/transitions",
        json={"to_status": "cancelled", "reason": REASON},
    )
    columns = advisor.get("/api/board").json()["columns"]
    assert all(column["cards"] == [] for column in columns)


@pytest.mark.req("NFR-04")
def test_teknisyen_pano_atama_ve_kalem_yollarini_kullanamaz(
    factory, clock, technician, work_order_id
):
    assert technician.get("/api/board").status_code == 403
    assert technician.get("/api/technicians").status_code == 403
    path = f"/api/work-orders/{work_order_id}"
    body = assign_body(factory, clock)
    assert technician.post(f"{path}/assign", json=body).status_code == 403
    assert technician.post(f"{path}/lines", json=PART).status_code == 403
    assert technician.get(path).status_code == 403  # atanmamış iş emri


@pytest.mark.req("FR-06")
def test_atanabilecek_teknisyenler(factory, advisor):
    (only,) = advisor.get("/api/technicians").json()
    assert only["id"] == staff_id(factory, "usta")


ROLE_KINDS = {"yonetici": "manager", "danisman": "advisor", "usta": "technician"}


@pytest.mark.req("BR-12")
def test_durum_yolu_br12_tablosunun_her_hucresini_uygular(
    factory, clock, work_order_id
):
    """Her kaynak-hedef çifti ve her personel rolü API'den denenir.

    İzinli geçiş 200; tabloda olmayan 409; rolün tetikleyemediği (sistemin
    geçişleri dahil) 403. Beklenen tablo BR-12'den elle yazıldı (test_workflow).
    """
    clients = {name: client_for(factory, clock, name) for name in USERS}
    technician_id = staff_id(factory, "usta")
    wrong = []
    for source in STATUSES:
        for target in STATUSES:
            if source == target:
                continue
            for name, client in clients.items():
                with factory.begin() as session:
                    closed = source in ("delivered", "cancelled")
                    session.execute(
                        update(WorkOrder)
                        .where(WorkOrder.id == work_order_id)
                        .values(
                            status=source,
                            technician_id=technician_id,
                            closed_at=clock.now() if closed else None,
                            cancel_reason=REASON if source == "cancelled" else None,
                        )
                    )
                allowed = EXPECTED.get((source, target))
                expected = (
                    409
                    if allowed is None
                    else 200 if ROLE_KINDS[name] in allowed else 403
                )
                # Teknisyen durumu kendi iş ekranından değiştirir (UC-05).
                root = "my-jobs" if name == "usta" else "work-orders"
                response = client.post(
                    f"/api/{root}/{work_order_id}/transitions",
                    json={"to_status": target, "reason": REASON},
                )
                if response.status_code != expected:
                    wrong.append((source, target, name, response.status_code))
    assert wrong == []
