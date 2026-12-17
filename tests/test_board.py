"""Atölye panosu ekleri (FR-08, FR-24): danışman kartının ekleri ve fiyatsız
pano (TV modu, teknisyen). Veriler sentetiktir.
"""

import pytest
from factories import make_line
from test_api_jobs import job_id, other, price_keys, technician  # noqa: F401
from test_api_workorders import advisor, factory, work_order_id  # noqa: F401

from servisflow.repository.models import WorkOrder

pytestmark = pytest.mark.req("FR-24")


def cards(body):
    return [card for column in body["columns"] for card in column["cards"]]


def test_danisman_kartinda_musteri_toplam_odeme_ve_onay_bekleyen(
    factory, clock, advisor, job_id  # noqa: F811
):
    with factory.begin() as session:
        order = session.get(WorkOrder, job_id)
        make_line(session, clock, order, "approved")
        make_line(session, clock, order)  # önerildi
    (card,) = cards(advisor.get("/api/board").json())
    assert card["customer_name"]
    assert card["approved_total_kurus"] == 288_000
    assert card["payment_status"] == "unpaid"
    assert card["proposed_count"] == 1
    assert (card["link_sent"], card["link_opened_at"]) == (False, None)


@pytest.mark.req("FR-08")
def test_teknisyen_fiyatsiz_panoyu_gorur_masa_panosunu_goremez(
    technician, other, job_id  # noqa: F811
):
    assert technician.get("/api/board").status_code == 403
    response = technician.get("/api/workshop-board")
    assert response.status_code == 200
    body = response.json()
    assert price_keys(body) == []
    assert "customer_name" not in str(body)
    (card,) = cards(body)
    assert card["mine"] is True
    (others_card,) = cards(other.get("/api/workshop-board").json())
    assert others_card["mine"] is False


def test_tv_modu_yanitinda_tutar_yok(advisor, job_id):  # noqa: F811
    body = advisor.get("/api/workshop-board").json()
    assert price_keys(body) == []
    assert [column["status"] for column in body["columns"]] == [
        "open",
        "diagnosis",
        "awaiting_approval",
        "in_progress",
        "awaiting_parts",
        "ready",
    ]
