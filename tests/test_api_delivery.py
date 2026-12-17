"""UC-07 API yolları: kapanış ekranı, kapanış, fiş imzası (FR-14, FR-19, FR-32;
BR-14, BR-22; NFR-07). Eş zamanlı kapanış `RaceClock` ile sınanır. Kişiler
sentetiktir.
"""

import base64

import pytest
from factories import make_line, make_staff, make_work_order
from sqlalchemy import func, select
from test_api_concurrency import RaceClock, race
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_approvals import _status, signature_png

from servisflow.repository.models import (
    OdometerReading,
    ServiceSlip,
    Signature,
    Staff,
    StatusChange,
    WorkOrder,
)

KM_IN = 84_200


def body(**changes):
    values = {
        "km_out": KM_IN + 70,
        "received_by_name": "Deneme Teslim Alan",
        "declaration_accepted": True,
        "signature_png_base64": base64.b64encode(signature_png()).decode(),
        "next_service_km": 99_200,
        "next_service_date": "2027-03-12",
    }
    return values | changes


@pytest.fixture
def race_clock(clock):
    return RaceClock(clock)


@pytest.fixture
def order_id(factory, race_clock):  # noqa: F811
    with factory.begin() as session:
        advisor = session.query(Staff).filter_by(username="danisman").one()
        order = make_work_order(session, race_clock, advisor)
        make_line(session, race_clock, order, "approved")
        make_line(session, race_clock, order, "deferred")
        _status(session, order, "ready")
        return order.id


@pytest.fixture
def desk(factory, race_clock):  # noqa: F811
    return client_for(factory, race_clock, "danisman")


def counts(factory, work_order_id):  # noqa: F811
    with factory() as session:
        return (
            session.get(WorkOrder, work_order_id).status,
            session.scalar(select(func.count()).select_from(ServiceSlip)),
            session.scalar(select(func.count()).select_from(Signature)),
            session.scalar(
                select(func.count()).where(StatusChange.to_status == "delivered")
            ),
            session.scalar(
                select(func.count()).where(OdometerReading.source == "delivery")
            ),
        )


@pytest.mark.req("FR-14")
def test_kapanis_fisi_ve_gorunumu_doner(desk, order_id):
    before = desk.get(f"/api/work-orders/{order_id}/delivery")
    assert before.status_code == 200
    assert before.json()["slip"] is None
    assert (before.json()["km_in"], before.json()["proposed_count"]) == (KM_IN, 0)
    response = desk.post(f"/api/work-orders/{order_id}/close", json=body())
    assert response.status_code == 200, response.text
    out = response.json()
    assert out["status"] == "delivered"
    assert out["slip"]["km_out"] == KM_IN + 70
    assert out["slip"]["next_service_date"] == "2027-03-12"
    assert out["slip"]["totals"] == out["totals"]
    assert out["totals"]["total_kurus"] == 288_000  # 2.400 TL + %20 KDV
    assert [line["approval_status"] for line in out["deferred"]] == ["deferred"]
    png = desk.get(f"/api/work-orders/{order_id}/slip/signature")
    assert png.headers["content-type"] == "image/png"
    assert png.headers["cache-control"] == "private, no-store"


@pytest.mark.req("BR-14")
def test_eksik_madde_400_ve_mesajda_eksikler(desk, factory, order_id):  # noqa: F811
    response = desk.post(
        f"/api/work-orders/{order_id}/close",
        json=body(km_out=KM_IN - 1, signature_png_base64=None),
    )
    assert response.status_code == 400
    message = response.json()["message"]
    assert "çıkış km" in message and "imzası" in message
    assert counts(factory, order_id) == ("ready", 0, 0, 0, 0)


@pytest.mark.req("FR-19")
def test_cozulmeyen_imza_400(desk, factory, order_id):  # noqa: F811
    response = desk.post(
        f"/api/work-orders/{order_id}/close", json=body(signature_png_base64="%%%")
    )
    assert response.status_code == 400
    assert counts(factory, order_id)[0] == "ready"


@pytest.mark.req("BR-14")
def test_teknisyen_kapanis_yollarina_403(factory, race_clock, order_id):  # noqa: F811
    technician = client_for(factory, race_clock, "usta")
    assert technician.get(f"/api/work-orders/{order_id}/delivery").status_code == 403
    assert (
        technician.post(f"/api/work-orders/{order_id}/close", json=body()).status_code
        == 403
    )


@pytest.mark.req("NFR-07")
def test_kapanis_yarida_kalirsa_hicbir_sey_yazilmaz(
    desk, factory, order_id  # noqa: F811
):
    """Fiş satırı veritabanında reddedilirse (iş emrine önceden yazılmış bir
    fiş tekil anahtara takılır) aynı işlemdeki geçiş, imza ve km okuması da
    geri alınır; yarım kapanış kalmaz."""
    with factory.begin() as session:
        signer = make_staff(session)
        earlier = Signature(
            signer_name="Önceki",
            signer_role="received_by",
            data=b"x",
            size_bytes=1,
            sha256="0" * 64,
            signed_at=session.get(WorkOrder, order_id).opened_at,
        )
        session.add(earlier)
        session.flush()
        session.add(
            ServiceSlip(
                work_order_id=order_id,
                signature_id=earlier.id,
                delivered_by_id=signer.id,
                km_out=KM_IN,
                received_by_name="Önceki",
                declaration_accepted=True,
                total_net_kurus=0,
                total_vat_kurus=0,
                total_kurus=0,
                delivered_at=session.get(WorkOrder, order_id).opened_at,
            )
        )
    response = desk.post(f"/api/work-orders/{order_id}/close", json=body())
    assert response.status_code == 500
    assert counts(factory, order_id) == ("ready", 1, 1, 0, 0)


@pytest.mark.req("NFR-07")
@pytest.mark.req("BR-14")
def test_es_zamanli_iki_kapanistan_yalniz_biri_fis_uretir(
    factory, race_clock, desk, order_id  # noqa: F811
):
    """İkinci kapanış, ilki denetimden sonra saati okurken gelir. Yazma kilidi
    onu bekletir; sonra teslim edilmiş iş emrini görür ve 409 alır."""
    desk2 = client_for(factory, race_clock, "yonetici")
    first, second, finished = race(
        race_clock,
        "close_work_order",
        lambda: desk.post(f"/api/work-orders/{order_id}/close", json=body()),
        lambda: desk2.post(
            f"/api/work-orders/{order_id}/close", json=body(km_out=KM_IN + 90)
        ),
    )
    assert first.status_code == 200, first.text
    assert second.status_code == 409
    assert finished == ["first", "second"]
    assert counts(factory, order_id) == ("delivered", 1, 1, 1, 1)
    assert first.json()["slip"]["km_out"] == KM_IN + 70
