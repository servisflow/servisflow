"""UC-05 API yolları: işlerim, iş detayı, bulgu ve fiyatsız kalem önerisi.

FR-09, FR-10, BR-12, BR-13 (KT-2), NFR-04; ADR-007 (hata gövdesi), ADR-012
(fotoğraf). Teknisyen yanıtlarında fiyat alanı olmadığı, bütün yanıt
gövdeleri gezilerek denetlenir. Kişiler ve fotoğraflar sentetiktir.
"""

import io
import re
from datetime import timedelta

import pytest
from factories import make_staff, make_work_order
from fastapi import UploadFile
from fastapi.routing import iter_route_contexts
from PIL import Image
from sqlalchemy import func, select, update
from test_api_workorders import (
    PAROLA_OZETI,
    REASON,
    assign_body,
    client_for,
    staff_id,
)
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_api_workorders import work_order_id  # noqa: F401 (fixture)

from servisflow.api import jobs as api_jobs
from servisflow.api import workorders as api_workorders
from servisflow.repository.models import (
    Finding,
    LineItem,
    Photo,
    Staff,
    StatusChange,
    WorkOrder,
)
from servisflow.services.access import Actor, Role
from servisflow.services.errors import PermissionDeniedError, ValidationError

NOTE = "Ön balatalar 2 mm kaldı."
PERMISSION_DENIED = "Bu işlem için yetkiniz yok."  # UC-04'teki ret
LABOR = {"kind": "labor", "description": "Fren diski değişimi", "quantity": "1.5"}
# Fiyatla ilgili her ad; teknisyen yanıtında hiçbiri anahtar olarak geçmez.
PRICE_WORDS = ("price", "kurus", "amount", "total", "vat", "rate", "defaults")


def jpeg():
    out = io.BytesIO()
    Image.new("RGB", (40, 30), "gray").save(out, format="JPEG")
    return out.getvalue()


JPEG = jpeg()


def photos(count=1, data=JPEG):
    return [("photos", (f"bulgu{i}.jpg", data, "image/jpeg")) for i in range(count)]


@pytest.fixture
def advisor(factory, clock):  # noqa: F811
    return client_for(factory, clock, "danisman")


@pytest.fixture
def technician(factory, clock):  # noqa: F811
    return client_for(factory, clock, "usta")


@pytest.fixture
def other(factory, clock):  # noqa: F811
    with factory.begin() as session:
        make_staff(session, Role.TECHNICIAN, password_hash=PAROLA_OZETI).username = (
            "usta2"
        )
    return client_for(factory, clock, "usta2")


@pytest.fixture
def job_id(factory, clock, advisor, work_order_id):  # noqa: F811
    """Teknisyene atanmış, Teşhis'teki iş emri."""
    body = assign_body(factory, clock)
    response = advisor.post(f"/api/work-orders/{work_order_id}/assign", json=body)
    assert response.status_code == 200
    return work_order_id


def price_keys(body, path="$"):
    """Yanıt gövdesinde fiyatla ilgili anahtarlar (iç içe her düzeyde)."""
    if isinstance(body, dict):
        found = [f"{path}.{k}" for k in body if any(w in k for w in PRICE_WORDS)]
        for key, value in body.items():
            found += price_keys(value, f"{path}.{key}")
        return found
    if isinstance(body, list):
        return [key for item in body for key in price_keys(item, f"{path}[]")]
    return []


def add_finding(client, job_id, color="urgent", note=NOTE, files=None):
    data = {"color": color} if note is None else {"color": color, "note": note}
    return client.post(
        f"/api/work-orders/{job_id}/findings",
        data=data,
        files=photos() if files is None else files,
    )


def count(factory, model):  # noqa: F811
    with factory() as session:
        return session.scalar(select(func.count()).select_from(model))


# --- İşlerim (FR-09) ------------------------------------------------------------


def put(factory, work_order_id, **values):  # noqa: F811
    with factory.begin() as session:
        session.execute(
            update(WorkOrder).where(WorkOrder.id == work_order_id).values(**values)
        )


@pytest.mark.req("FR-09")
def test_islerim_yalniz_kendi_kapanmamis_islerini_soz_zamanina_gore_dizer(
    factory, clock, advisor, technician, other  # noqa: F811
):
    with factory.begin() as session:
        desk = session.query(Staff).filter_by(username="danisman").one()
        ids = [make_work_order(session, clock, desk).id for _ in range(5)]
    me, them = staff_id(factory, "usta"), staff_id(factory, "usta2")
    soon, late = clock.now() + timedelta(hours=2), clock.now() + timedelta(hours=8)
    put(factory, ids[0], technician_id=me, status="diagnosis", promised_at=late)
    put(factory, ids[1], technician_id=me, status="in_progress", promised_at=soon)
    put(factory, ids[2], technician_id=me, status="awaiting_parts")
    put(factory, ids[3], technician_id=them, status="diagnosis", promised_at=soon)
    put(
        factory,
        ids[4],
        technician_id=me,
        status="cancelled",
        closed_at=clock.now(),
        cancel_reason=REASON,
    )
    cards = technician.get("/api/my-jobs").json()
    assert [card["work_order_id"] for card in cards] == [ids[1], ids[0], ids[2]]
    assert cards[2]["promised_at"] is None
    assert [card["work_order_id"] for card in other.get("/api/my-jobs").json()] == [
        ids[3]
    ]
    assert price_keys(cards) == []


@pytest.mark.req("BR-15")
def test_islerimde_gecikme(factory, clock, technician, job_id):  # noqa: F811
    put(factory, job_id, promised_at=clock.now() - timedelta(minutes=1))
    (card,) = technician.get("/api/my-jobs").json()
    assert card["late"] is True
    assert technician.get(f"/api/my-jobs/{job_id}").json()["late"] is True


@pytest.mark.req("NFR-04")
def test_baska_teknisyenin_isi_kimlikle_de_acilmaz(other, job_id):
    for response in (
        other.get(f"/api/my-jobs/{job_id}"),
        other.get(f"/api/work-orders/{job_id}/intake"),
        other.post(f"/api/my-jobs/{job_id}/transitions", json={"to_status": "ready"}),
        add_finding(other, job_id),
    ):
        assert response.status_code == 403
        assert response.json() == {"message": PERMISSION_DENIED}


@pytest.mark.parametrize(
    "path, status",
    [("/api/my-jobs/999", 404), ("/api/my-jobs/99999999999999999999", 400)],
)
def test_olmayan_ve_tasan_kimlik(technician, path, status):
    assert technician.get(path).status_code == status


# --- Fiyat (FR-10) --------------------------------------------------------------


@pytest.mark.req("FR-10")
def test_fiyatli_detay_ve_masa_yollari_teknisyene_kapalidir(
    factory, technician, job_id  # noqa: F811
):
    assert technician.get(f"/api/work-orders/{job_id}").status_code == 403
    # Masa yolu geçişi yapsa bile yanıtı fiyatlıdır; istek geri alınır.
    response = technician.post(
        f"/api/work-orders/{job_id}/transitions", json={"to_status": "in_progress"}
    )
    assert response.status_code == 403
    with factory() as session:
        assert session.get(WorkOrder, job_id).status == "diagnosis"


@pytest.mark.req("NFR-04")
@pytest.mark.xfail(strict=True, reason="yetki servis çağrısından sonra denetleniyor")
def test_teknisyen_masa_yollarinda_servisten_once_403_alir(
    factory, technician, job_id  # noqa: F811
):
    """Masa yolu yetkiyi servis çağrısından önce denetler. Sonra denetlerse
    teknisyen önerili kalemde 409, olmayan iş emrinde 404 alır; yanıt iş
    emrinin var olup olmadığını sızdırır (c4 kanıtı)."""
    finding = add_finding(technician, job_id).json()["findings"][0]
    technician.post(f"/api/findings/{finding['id']}/lines", json=LABOR)
    with factory() as session:
        before = session.scalar(select(func.count()).select_from(StatusChange))
    routes = [
        (method, re.sub(r"{[^}]+}", str(record), route.path_format))
        for route in iter_route_contexts(technician.app.routes)
        if route.endpoint.__module__ == api_workorders.__name__
        for method in sorted(route.methods)
        for record in (job_id, 999_999)
    ]
    answers = {
        (method, path): technician.request(method, path, json={}).status_code
        for method, path in routes
    }
    transitions = f"/api/work-orders/{job_id}/transitions"
    answers["POST", "in_progress"] = technician.post(
        transitions, json={"to_status": "in_progress"}
    ).status_code
    answers["POST", "ready"] = technician.post(
        transitions, json={"to_status": "ready"}
    ).status_code
    assert {key: code for key, code in answers.items() if code != 403} == {}
    assert len(routes) > 10
    with factory() as session:
        after = session.scalar(select(func.count()).select_from(StatusChange))
        assert (session.get(WorkOrder, job_id).status, after) == ("diagnosis", before)


@pytest.mark.req("FR-10")
def test_teknisyen_yanitlarinda_fiyat_yoktur(
    factory, advisor, technician, job_id  # noqa: F811
):
    finding = add_finding(technician, job_id).json()["findings"][0]
    advisor.post(
        f"/api/work-orders/{job_id}/lines",
        json={
            "kind": "part",
            "description": "Silecek",
            "quantity": "1",
            "unit": "adet",
            "unit_price_try": "300",
            "vat_rate": 20,
        },
    )
    responses = [
        technician.get("/api/my-jobs"),
        technician.get(f"/api/my-jobs/{job_id}"),
        technician.post(f"/api/findings/{finding['id']}/lines", json=LABOR),
        add_finding(technician, job_id, "ok", None, []),
        technician.post(
            f"/api/my-jobs/{job_id}/transitions", json={"to_status": "in_progress"}
        ),
    ]
    bodies = [response.json() for response in responses]
    assert [r.status_code for r in responses] == [200, 200, 201, 201, 409]
    assert [len(b["lines"]) for b in bodies[1:4]] == [1, 2, 2]
    assert [key for body in bodies for key in price_keys(body)] == []


@pytest.mark.req("FR-10")
@pytest.mark.parametrize(
    "extra", [{"unit_price_try": "1500"}, {"vat_rate": 20}, {"unit_price_kurus": 1}]
)
def test_teknisyenin_fiyat_gondermesi_reddedilir(
    factory, technician, job_id, extra  # noqa: F811
):
    finding = add_finding(technician, job_id).json()["findings"][0]
    response = technician.post(
        f"/api/findings/{finding['id']}/lines", json={**LABOR, **extra}
    )
    assert response.status_code == 400
    assert count(factory, LineItem) == 0


@pytest.mark.req("FR-10")
def test_teknisyen_masa_kalem_yollarini_kullanamaz(
    factory, technician, job_id  # noqa: F811
):
    line = {**LABOR, "unit_price_try": "1500", "vat_rate": 20}
    response = technician.post(f"/api/work-orders/{job_id}/lines", json=line)
    assert response.status_code == 403
    assert count(factory, LineItem) == 0


# --- Bulgu (KT-2, ADR-012) ------------------------------------------------------


@pytest.mark.req("BR-13")
@pytest.mark.parametrize(
    "color, note, files, field",
    [
        ("ok", None, [], None),
        ("soon", NOTE, photos(2), None),
        ("urgent", NOTE, [], "photos"),
        ("urgent", None, photos(), "note"),
        ("soon", "", [], "note"),
        ("", NOTE, photos(), "color"),
        ("urgent", "Balata\0bitti", photos(), "note"),
        ("urgent", NOTE, photos(data=b"%PDF-1.4 sahte"), "photos"),
        ("ok", None, photos(6), "photos"),
    ],
)
def test_bulgu_alan_hatasi_alanla_doner(
    factory, technician, job_id, color, note, files, field  # noqa: F811
):
    response = add_finding(technician, job_id, color, note, files)
    if field is None:
        assert response.status_code == 201
        (finding,) = response.json()["findings"]
        assert (finding["color"], finding["note"]) == (color, note)
        assert len(finding["photo_ids"]) == len(files)
    else:
        assert response.status_code == 400
        assert response.json()["field"] == field
        assert count(factory, Finding) == 0


@pytest.mark.req("FR-10")
def test_bulgu_notu_uzunlugu(technician, job_id):
    assert add_finding(technician, job_id, note="a" * 500).status_code == 201
    response = add_finding(technician, job_id, note="a" * 501)
    assert response.json()["field"] == "note"
    assert add_finding(technician, job_id, note="a" * 1001).status_code == 400


@pytest.mark.req("FR-10")
def test_bulgu_fotografini_atanan_teknisyen_ve_danisman_gorur(
    advisor, technician, other, job_id
):
    finding = add_finding(technician, job_id).json()["findings"][0]
    (photo_id,) = finding["photo_ids"]
    for client, status in ((technician, 200), (advisor, 200), (other, 403)):
        assert client.get(f"/api/photos/{photo_id}").status_code == status


class CountingStream(io.BytesIO):
    """Yüklenen dosya gibi davranır; sunucunun kaç bayt okuduğunu sayar."""

    def __init__(self):
        super().__init__(JPEG)
        self.bytes_read = 0

    def read(self, size=-1):
        chunk = super().read(size)
        self.bytes_read += len(chunk)
        return chunk


@pytest.mark.req("NFR-04")
def test_yetkisiz_bulgu_isteginde_fotograflar_okunmaz(
    factory, clock, job_id  # noqa: F811
):
    with factory() as session:
        other = Actor(make_staff(session, Role.TECHNICIAN).id, Role.TECHNICIAN)
        streams = [CountingStream() for _ in range(2)]
        with pytest.raises(PermissionDeniedError):
            api_jobs.add_finding(
                work_order_id=job_id,
                session=session,
                clock=clock,
                actor=other,
                color="urgent",
                note=NOTE,
                photos=[UploadFile(file=s, filename="b.jpg") for s in streams],
            )
    assert sum(s.bytes_read for s in streams) == 0


@pytest.mark.req("FR-10")
def test_fazla_fotografta_fotograflar_okunmaz(factory, clock, job_id):  # noqa: F811
    with factory() as session:
        tech = Actor(staff_id(factory, "usta"), Role.TECHNICIAN)
        streams = [CountingStream() for _ in range(6)]
        with pytest.raises(ValidationError):
            api_jobs.add_finding(
                work_order_id=job_id,
                session=session,
                clock=clock,
                actor=tech,
                color="ok",
                note=None,
                photos=[UploadFile(file=s, filename="b.jpg") for s in streams],
            )
    assert sum(s.bytes_read for s in streams) == 0


# --- Öneri ve danışmanın iş emri (FR-10, BR-09) ---------------------------------


@pytest.mark.req("FR-10")
@pytest.mark.parametrize(
    "body, stored",
    [
        (LABOR, (150, "saat")),
        (
            {**LABOR, "quantity": "1000", "kind": "part", "unit": "adet"},
            (100_000, "adet"),
        ),
    ],
)
def test_oneri_danismanin_is_emrinde_fiyatsiz_gorunur(
    advisor, technician, job_id, body, stored
):
    finding = add_finding(technician, job_id).json()["findings"][0]
    response = technician.post(f"/api/findings/{finding['id']}/lines", json=body)
    assert response.status_code == 201
    (line,) = response.json()["lines"]
    assert (line["finding_id"], line["approval_status"]) == (finding["id"], "proposed")
    detail = advisor.get(f"/api/work-orders/{job_id}").json()
    (desk_line,) = detail["lines"]
    assert (desk_line["quantity_x100"], desk_line["unit"]) == stored
    assert (desk_line["unit_price_kurus"], desk_line["amounts"]) == (None, None)
    assert desk_line["finding_id"] == finding["id"]
    assert detail["totals"]["unpriced"] == 1
    assert [f["id"] for f in detail["findings"]] == [finding["id"]]


@pytest.mark.req("FR-10")
@pytest.mark.parametrize(
    "body, field",
    [
        ({**LABOR, "quantity": None}, "quantity"),
        ({**LABOR, "quantity": "100.5"}, "quantity"),
        ({**LABOR, "description": " "}, "description"),
        ({**LABOR, "kind": "part", "unit": ""}, "unit"),
    ],
)
def test_oneri_alan_hatasi_alanla_doner(
    factory, technician, job_id, body, field  # noqa: F811
):
    finding = add_finding(technician, job_id).json()["findings"][0]
    response = technician.post(f"/api/findings/{finding['id']}/lines", json=body)
    assert (response.status_code, response.json()["field"]) == (400, field)
    assert count(factory, LineItem) == 0


@pytest.mark.req("NFR-04")
def test_baska_teknisyen_oneri_yapamaz(technician, other, job_id):
    finding = add_finding(technician, job_id).json()["findings"][0]
    response = other.post(f"/api/findings/{finding['id']}/lines", json=LABOR)
    assert response.status_code == 403


# --- Teknisyenin geçişleri (BR-12, UC-05 5a, 5b) --------------------------------


@pytest.mark.req("BR-12")
def test_teknisyen_ek_is_yok_parca_bekliyor_ve_isler_bitti(
    factory, technician, job_id  # noqa: F811
):
    path = f"/api/my-jobs/{job_id}"
    assert technician.get(path).json()["transitions"] == ["in_progress"]
    steps = ["in_progress", "awaiting_parts", "in_progress", "ready"]
    for target in steps:
        response = technician.post(f"{path}/transitions", json={"to_status": target})
        assert (response.status_code, response.json()["status"]) == (200, target)
    history = technician.get(path).json()["history"]
    assert [h["to_status"] for h in history[-4:]] == steps
    assert {h["staff_name"] for h in history[-4:]} == {session_name(factory, "usta")}


def session_name(factory, username):  # noqa: F811
    with factory() as session:
        return session.query(Staff.full_name).filter_by(username=username).scalar()


@pytest.mark.req("BR-12")
def test_onerilen_kalem_varken_isler_bitti_reddedilir(
    factory, technician, job_id  # noqa: F811
):
    path = f"/api/my-jobs/{job_id}"
    technician.post(f"{path}/transitions", json={"to_status": "in_progress"})
    finding = add_finding(technician, job_id).json()["findings"][0]
    technician.post(f"/api/findings/{finding['id']}/lines", json=LABOR)
    response = technician.post(f"{path}/transitions", json={"to_status": "ready"})
    assert response.status_code == 409
    assert technician.get(path).json()["status"] == "in_progress"


@pytest.mark.req("FR-10")
def test_bulgu_ve_oneri_teshis_ve_islemde_acik(
    factory, technician, job_id  # noqa: F811
):
    path = f"/api/my-jobs/{job_id}"
    finding = add_finding(technician, job_id).json()["findings"][0]
    technician.post(f"{path}/transitions", json={"to_status": "in_progress"})
    technician.post(f"{path}/transitions", json={"to_status": "awaiting_parts"})
    assert technician.get(path).json()["findings_open"] is False
    assert add_finding(technician, job_id).status_code == 409
    response = technician.post(f"/api/findings/{finding['id']}/lines", json=LABOR)
    assert response.status_code == 409
    assert count(factory, Photo) == 1
