"""UC-06 API yolları: onay isteme, müşteri sayfası, karar, telefonla karar.

Her alternatif akış bir testtir (2a, 2b, 3a, 4a, 5a, 6a, 6b, 7a). Müşteri
yolları oturumsuz ve CSRF başlıksız çağrılır (ADR-011, ADR-016). Kişiler
sentetiktir.
"""

import base64
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select, update
from test_api_workorders import assign_body, client_for
from test_api_workorders import factory, work_order_id  # noqa: F401 (fixture)
from test_approvals import signature_png

from servisflow.api import app as app_module
from servisflow.api.app import build_app
from servisflow.repository.models import (
    Approval,
    ApprovalLink,
    Finding,
    LineItem,
    Photo,
    ShopSettings,
    Signature,
    WorkOrder,
)
from servisflow.services import approvals as approvals_service

KEY = b"k" * 32
LABOR = {"kind": "labor", "description": "Ön balata işçiliği", "quantity": "1"}
PART = {
    "kind": "part",
    "description": "Ön balata takımı",
    "quantity": "1",
    "unit": "takım",
}

LONG_AGO = datetime(2000, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def advisor(factory, clock):  # noqa: F811
    client = client_for(factory, clock, "danisman")
    client.app.state.link_key = KEY
    return client


@pytest.fixture
def technician(factory, clock):  # noqa: F811
    return client_for(factory, clock, "usta")


@pytest.fixture
def customer(factory, clock):  # noqa: F811
    """Oturumsuz tarayıcı: çerez ve CSRF başlığı yok."""
    return TestClient(
        build_app(factory, clock, None, link_key=KEY), base_url="https://testserver"
    )


@pytest.fixture
def order(factory, advisor, technician, work_order_id):  # noqa: F811
    """Teşhis'te iş emri: kırmızı bulgu ve fotoğrafı, bulguya bağlı iki öneri
    (danışman fiyatlar) ve servis ayarı."""
    with factory.begin() as session:
        session.add(
            ShopSettings(
                name="Deneme Oto Servis",
                phone="2165550101",
                address="Deneme Mah. Örnek Sok. No: 1",
                hourly_rate_kurus=150_000,
                default_vat_rate=20,
            )
        )
    path = f"/api/work-orders/{work_order_id}"
    clock = advisor.app.state.clock
    assert advisor.post(f"{path}/assign", json=assign_body(factory, clock)).is_success
    job = technician.post(
        f"{path}/findings",
        data={"color": "urgent", "note": "Ön balatalar 2 mm."},
        files=[("photos", ("b.png", signature_png(), "image/png"))],
    ).json()
    finding = job["findings"][0]
    for body in (LABOR, PART):
        proposed = technician.post(f"/api/findings/{finding['id']}/lines", json=body)
        assert proposed.is_success
    lines = advisor.get(path).json()["lines"]
    return {"id": work_order_id, "path": path, "lines": lines, "finding": finding}


def price(advisor, line, amount):
    body = {
        "kind": line["kind"],
        "description": line["description"],
        "quantity": str(line["quantity_x100"] / 100),
        "unit": line["unit"],
        "unit_price_try": amount,
        "vat_rate": 20,
    }
    return advisor.put(f"/api/lines/{line['id']}", json=body)


@pytest.fixture
def priced(advisor, order):
    labor, part = order["lines"]
    assert price(advisor, labor, "1500").is_success
    assert price(advisor, part, "2400").is_success
    return order


@pytest.fixture
def token(advisor, priced):
    response = advisor.post(f"{priced['path']}/approval-request")
    assert response.status_code == 200
    priced["offer_round"] = response.json()["work_order"]["offer_round"]
    return response.json()["url"].rsplit("/", 1)[1]


def decision_body(order, *decisions, png=None, **kw):
    return {
        "decisions": [
            {"line_id": line["id"], "decision": d}
            for line, d in zip(order["lines"], decisions)
        ],
        "offer_round": order.get("offer_round"),
        "approver_name": kw.get("name", "Deneme Müşteri"),
        "declaration_accepted": kw.get("declaration", True),
        "signature_png_base64": base64.b64encode(png or signature_png()).decode(),
    }


def count(factory, model):  # noqa: F811
    with factory() as session:
        return session.scalar(select(func.count()).select_from(model))


@pytest.mark.req("FR-11")
def test_onay_istegi_mesaj_whatsapp_ve_onay_bekliyor(advisor, priced):
    response = advisor.post(f"{priced['path']}/approval-request")
    body = response.json()
    assert response.status_code == 200
    assert body["url"].startswith("https://testserver/l/")
    assert body["url"] in body["message"] and "Deneme Oto Servis" in body["message"]
    assert body["whatsapp_url"].startswith("https://wa.me/90555")
    assert body["work_order"]["status"] == "awaiting_approval"
    again = advisor.post(f"{priced['path']}/approval-request").json()
    assert again["url"] == body["url"]  # 2b: aynı link


@pytest.mark.req("BR-10")
def test_fiyati_eksik_kalemle_onay_istenmez_2a(advisor, order):
    response = advisor.post(f"{order['path']}/approval-request")
    assert response.status_code == 409
    assert "Fiyatı girilmemiş 2" in response.json()["message"]
    assert advisor.get(order["path"]).json()["status"] == "diagnosis"


def test_teknisyen_onay_isteyemez_ve_telefon_karari_giremez(technician, priced):
    for path in ("approval-request", "phone-decision"):
        response = technician.post(f"{priced['path']}/{path}", json={})
        assert response.status_code == 403


@pytest.mark.req("FR-12")
def test_musteri_sayfasi_ve_karar_tam_akis(
    advisor, customer, factory, token, priced  # noqa: F811
):  # noqa: F811
    view = customer.get(f"/api/public/links/{token}").json()
    assert view["decision_open"] and view["shop_phone"] == "2165550101"
    (finding,) = view["findings"]
    assert [line["total_kurus"] for line in finding["lines"]] == [180_000, 288_000]
    assert "phone" not in str({k: v for k, v in view.items() if k != "shop_phone"})

    response = customer.post(
        f"/api/public/links/{token}/decision",
        json=decision_body(priced, "approved", "deferred"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["outcome"] == "recorded" and not body["view"]["decision_open"]
    assert body["view"]["approved_total_kurus"] == 180_000

    detail = advisor.get(priced["path"]).json()
    assert detail["status"] == "in_progress"
    assert [line["approval_status"] for line in detail["lines"]] == [
        "approved",
        "deferred",
    ]
    (record,) = detail["approvals"]
    assert (record["channel"], record["signed"]) == ("link", True)
    assert record["approved_total_kurus"] == 180_000


@pytest.mark.req("BR-10")
def test_ikinci_gonderim_kararınız_alindi_6a(
    customer, factory, token, priced  # noqa: F811
):  # noqa: F811
    path = f"/api/public/links/{token}/decision"
    body = decision_body(priced, "approved", "approved")
    assert customer.post(path, json=body).json()["outcome"] == "recorded"
    again = customer.post(path, json=body)
    assert again.status_code == 200
    assert again.json()["outcome"] == "already_recorded"
    assert (count(factory, Approval), count(factory, Signature)) == (1, 1)


@pytest.mark.req("BR-12")
def test_hepsi_ertelenince_onay_bekliyorda_kalir_7a(advisor, customer, token, priced):
    body = decision_body(priced, "deferred", "deferred")
    response = customer.post(f"/api/public/links/{token}/decision", json=body)
    assert response.json()["outcome"] == "recorded"
    assert advisor.get(priced["path"]).json()["status"] == "awaiting_approval"


def withdraw(advisor, order):
    """Danışman onay isteğini geri çeker: Onay bekliyor -> Teşhis (BR-12)."""
    return advisor.post(f"{order['path']}/transitions", json={"to_status": "diagnosis"})


def add_proposal(advisor, technician, order, amount="900"):
    """Teknisyen bulguya yeni öneri ekler, danışman fiyatlar."""
    finding = order["finding"]
    body = {"kind": "labor", "description": "Disk tornalama", "quantity": "1"}
    response = technician.post(f"/api/findings/{finding['id']}/lines", json=body)
    assert response.is_success
    new = response.json()["lines"][-1]
    assert price(advisor, {**new, "unit": "saat"}, amount).is_success
    return new


@pytest.mark.req("BR-12")
def test_hepsi_ertelenince_teshise_donulur_yeni_oneri_istenir_7a(
    advisor, technician, customer, token, priced
):
    """7a: hiçbir kalem onaylanmadı. Danışman iş emrini Teşhis'e döndürür;
    ertelenen kalemler ertelenmiş kalır, teknisyen yeni öneri ekler ve yeni
    "Onay iste" aynı linki verir."""
    body = decision_body(priced, "deferred", "deferred")
    assert customer.post(f"/api/public/links/{token}/decision", json=body).is_success
    back = withdraw(advisor, priced)
    assert back.status_code == 200
    detail = back.json()
    assert detail["status"] == "diagnosis" and detail["lines_open"]
    assert [line["approval_status"] for line in detail["lines"]] == ["deferred"] * 2
    new = add_proposal(advisor, technician, priced)
    again = advisor.post(f"{priced['path']}/approval-request")
    assert again.status_code == 200 and again.json()["url"].endswith(token)
    view = customer.get(f"/api/public/links/{token}").json()
    proposed = [
        line["id"]
        for line in view["findings"][0]["lines"]
        if line["approval_status"] == "proposed"
    ]
    assert view["decision_open"] and proposed == [new["id"]]


@pytest.mark.req("BR-12")
def test_onay_istegi_karardan_once_geri_cekilir_link_karari_kapanir(
    advisor, customer, factory, token, priced  # noqa: F811
):
    """Yanlış fiyat: danışman isteği geri çeker. Önerilen kalemler önerildi
    kalır ve yeniden düzenlenir; linkten karar reddedilir."""
    back = withdraw(advisor, priced)
    assert back.status_code == 200
    assert [line["approval_status"] for line in back.json()["lines"]] == [
        "proposed"
    ] * 2
    response = customer.post(
        f"/api/public/links/{token}/decision",
        json=decision_body(priced, "approved", "approved"),
    )
    assert response.status_code == 409
    assert response.json()["message"] == "Bu iş emri şu anda onay beklemiyor."
    assert not customer.get(f"/api/public/links/{token}").json()["decision_open"]
    assert count(factory, Approval) == 0
    assert price(advisor, priced["lines"][0], "1600").is_success


def reprice_and_request_again(advisor, order):
    """Danışman isteği geri çeker, fiyatı düzeltir ve yeniden onay ister."""
    assert withdraw(advisor, order).status_code == 200
    assert price(advisor, order["lines"][0], "1600").is_success
    again = advisor.post(f"{order['path']}/approval-request")
    assert again.status_code == 200
    return again.json()["work_order"]["offer_round"]


@pytest.mark.req("BR-10")
def test_eski_sayfanin_karari_yeni_fiyata_yazilmaz_d6(
    advisor, customer, factory, token, priced  # noqa: F811
):
    """Biçimsel modelde D6'nın 8 adımlık yolu: araç sahibi sayfayı açar;
    danışman isteği geri çeker, fiyatı değiştirir, yeniden onay ister; eski
    sayfadaki karar gelir. Müşterinin görmediği fiyat onaylanmış sayılmaz."""
    path = f"/api/public/links/{token}"
    seen = customer.get(path).json()
    reprice_and_request_again(advisor, priced)
    stale = decision_body(priced, "approved", "approved")
    stale["offer_round"] = seen.get("offer_round")
    response = customer.post(f"{path}/decision", json=stale)
    assert response.status_code == 409
    assert "yenileyip" in response.json()["message"]
    assert count(factory, Approval) == 0
    fresh = customer.get(path).json()
    assert fresh["offer_round"] != seen["offer_round"]
    body = {**stale, "offer_round": fresh["offer_round"]}
    response = customer.post(f"{path}/decision", json=body)
    assert response.status_code == 200
    assert response.json()["view"]["approved_total_kurus"] == 192_000 + 288_000


@pytest.mark.req("FR-13")
def test_eski_pencereden_telefon_karari_yeni_fiyata_yazilmaz_d6(
    advisor, factory, token, priced  # noqa: F811
):
    seen = advisor.get(priced["path"]).json()
    reprice_and_request_again(advisor, priced)
    body = decision_body(priced, "approved", "approved")
    phone = {
        "decisions": body["decisions"],
        "approver_name": "Deneme Müşteri",
        "offer_round": seen.get("offer_round"),
    }
    response = advisor.post(f"{priced['path']}/phone-decision", json=phone)
    assert response.status_code == 409
    assert count(factory, Approval) == 0


@pytest.mark.req("BR-10")
@pytest.mark.parametrize(
    "change, field",
    [
        ({"decisions": "first-only"}, None),
        ({"approver_name": " "}, None),
        ({"approver_name": "\u200b"}, None),
        ({"approver_name": "\u202eElif"}, None),
        ({"declaration_accepted": False}, "declaration_accepted"),
        ({"signature_png_base64": "%%%"}, None),
        (
            {
                "signature_png_base64": base64.b64encode(
                    signature_png(blank=True)
                ).decode()
            },
            None,
        ),
    ],
    ids=[
        "5a-karar-eksik",
        "ad",
        "ad-gorunmez",
        "ad-yon-degistiren",
        "beyan",
        "imza-bozuk",
        "6b-imza-bos",
    ],
)
def test_eksik_kararla_ya_da_imzasiz_gonderilemez(
    customer, factory, token, priced, change, field  # noqa: F811
):  # noqa: F811
    body = decision_body(priced, "approved", "approved")
    if change.get("decisions") == "first-only":
        body["decisions"] = body["decisions"][:1]
    else:
        body.update(change)
    response = customer.post(f"/api/public/links/{token}/decision", json=body)
    assert response.status_code == 400
    assert response.json().get("field") == field
    assert count(factory, Approval) == 0


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("case", ["bilinmeyen", "iptal", "teslim-31-gun"])
def test_gecersiz_ve_kapanmis_link_ayni_yaniti_alir_4a(
    advisor, customer, factory, token, priced, case  # noqa: F811
):
    if case == "bilinmeyen":
        token = "b" * 43
    elif case == "iptal":
        cancel = {"to_status": "cancelled", "reason": "Müşteri vazgeçti."}
        assert advisor.post(f"{priced['path']}/transitions", json=cancel).is_success
    else:
        with factory.begin() as session:
            session.execute(
                update(WorkOrder)
                .where(WorkOrder.id == priced["id"])
                .values(status="delivered", closed_at=LONG_AGO)
            )
    photo_id = priced["finding"]["photo_ids"][0]
    responses = [
        customer.get(f"/api/public/links/{token}"),
        customer.post(
            f"/api/public/links/{token}/decision",
            json=decision_body(priced, "approved", "approved"),
        ),
        customer.get(f"/api/public/links/{token}/photos/{photo_id}"),
    ]
    assert {r.status_code for r in responses} == {404}
    assert {r.text for r in responses} == {responses[0].text}
    assert set(responses[0].json()) == {"message"}


@pytest.mark.req("FR-30")
@pytest.mark.req("BR-11")
def test_teslimden_sonra_ozet_acik_karar_kapali(
    customer, factory, token, priced  # noqa: F811
):
    with factory.begin() as session:
        session.execute(
            update(WorkOrder)
            .where(WorkOrder.id == priced["id"])
            .values(status="delivered", closed_at=WorkOrder.opened_at)
        )
    view = customer.get(f"/api/public/links/{token}")
    assert view.status_code == 200, view.text
    body = view.json()
    assert (body["status"], body["decision_open"]) == ("delivered", False)
    assert body["payment_status"] in {"unpaid", "no_amount"}
    decision = customer.post(
        f"/api/public/links/{token}/decision",
        json=decision_body(priced, "approved", "approved"),
    )
    assert decision.status_code == 404
    photo_id = priced["finding"]["photo_ids"][0]
    assert customer.get(f"/api/public/links/{token}/photos/{photo_id}").is_success


@contextmanager
def write_lock_held(factory):  # noqa: F811
    """Başka bir bağlantı SQLite yazma kilidini tutar (ör. uzun bir personel
    işlemi). Kilit istemeyen istek beklemez; isteyen meşgul süresince bekler
    ve süre dolunca 500 alırdı."""
    other = sqlite3.connect(factory.kw["bind"].url.database, timeout=0)
    other.execute("BEGIN IMMEDIATE")
    try:
        yield
    finally:
        other.rollback()
        other.close()


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("case", ["bilinmeyen", "iptal"])
def test_gecersiz_link_yazma_kilidi_almaz_4a(
    advisor, customer, factory, token, priced, case  # noqa: F811
):
    """Bilinmeyen ya da kapanmış linkle gelen istek veritabanına yazmaz ve
    yazma kilidi istemez: rastgele anahtarla gelen istekler personelin
    işlemlerini bekletemez. Yanıt yine aynı 404'tür."""
    if case == "bilinmeyen":
        token = "b" * 43
    else:
        cancel = {"to_status": "cancelled", "reason": "Müşteri vazgeçti."}
        assert advisor.post(f"{priced['path']}/transitions", json=cancel).is_success
    with factory() as session:
        opened = session.scalar(select(ApprovalLink.last_opened_at))
    body = decision_body(priced, "approved", "approved")
    with write_lock_held(factory):
        started = time.monotonic()
        responses = [
            customer.get(f"/api/public/links/{token}"),
            customer.post(f"/api/public/links/{token}/decision", json=body),
        ]
        waited = time.monotonic() - started
    assert [r.status_code for r in responses] == [404, 404]
    assert waited < 1
    with factory() as session:
        assert session.scalar(select(ApprovalLink.last_opened_at)) == opened


@pytest.mark.req("NFR-07")
def test_imza_yazma_kilidinden_once_cozulur_ve_temizlenir(
    customer, factory, token, priced, monkeypatch  # noqa: F811
):
    """Yazma kilidini kendisi alan yolun kuralı (`deps.LOCK_IN_ROUTE`):
    kilitten önce yalnız okuma (link) ve PNG çözme yapılır, ilk yazma
    kilitten sonradır; kilit yalnız denetim ve yazma süresince tutulur
    (NFR-07)."""
    events = []
    engine = factory.kw["bind"]

    def record(_conn, _cursor, statement, *_):
        if statement == "BEGIN IMMEDIATE":
            events.append("kilit")
        elif "kilit" not in events and not statement.startswith("SELECT"):
            events.append(statement)

    real = approvals_service.sanitize_signature

    def sanitize(data):
        events.append("imza")
        return real(data)

    monkeypatch.setattr(approvals_service, "sanitize_signature", sanitize)
    event.listen(engine, "before_cursor_execute", record)
    try:
        response = customer.post(
            f"/api/public/links/{token}/decision",
            json=decision_body(priced, "approved", "approved"),
        )
    finally:
        event.remove(engine, "before_cursor_execute", record)
    assert response.status_code == 200
    assert events == ["imza", "kilit"]


@pytest.mark.req("NFR-05")
def test_musteri_yollarinda_istek_siniri_vardir(customer, factory):  # noqa: F811
    """Bir adresten dakikada en çok `PUBLIC_RATE_LIMIT` müşteri isteği;
    fazlası 429 ve Türkçe mesaj alır. Personel yolları sayılmaz."""
    path = "/api/public/links/" + "b" * 43
    for _ in range(app_module.PUBLIC_RATE_LIMIT):
        assert customer.get(path).status_code == 404
    response = customer.get(path)
    assert response.status_code == 429
    assert response.json() == {"message": app_module.RATE_LIMITED}
    assert customer.get("/api/auth/me").status_code == 401
    customer.app.state.clock.advance(timedelta(minutes=1))
    assert customer.get(path).status_code == 404


@pytest.mark.req("BR-11")
def test_sunucu_anahtari_degisince_eski_linkler_hemen_kapanir(
    advisor, customer, factory, token, priced  # noqa: F811
):
    """ADR-011: anahtar dosyası sızınca değiştirilir. Eski anahtarla
    türetilen her link, danışman yeniden onay istemeden kapanır; İşlemde'deki
    iş emrinin güncel linkini danışman "Linki göster" ile alır."""
    body = decision_body(priced, "approved", "approved")
    assert customer.post(f"/api/public/links/{token}/decision", json=body).is_success
    clock = advisor.app.state.clock
    rotated = TestClient(
        build_app(factory, clock, None, link_key=b"z" * 32),
        base_url="https://testserver",
    )
    photo_id = priced["finding"]["photo_ids"][0]
    old = [
        rotated.get(f"/api/public/links/{token}"),
        rotated.get(f"/api/public/links/{token}/photos/{photo_id}"),
    ]
    assert [r.status_code for r in old] == [404, 404]
    advisor.app.state.link_key = b"z" * 32
    shown = advisor.post(f"{priced['path']}/approval-link")
    assert shown.status_code == 200
    new = shown.json()["url"].rsplit("/", 1)[1]
    assert new != token and new in shown.json()["message"]
    assert shown.json()["work_order"]["status"] == "in_progress"
    assert rotated.get(f"/api/public/links/{new}").status_code == 200


@pytest.mark.req("FR-29")
def test_durum_linki_yoksa_uretilir_kapanmis_is_emrinde_verilmez(
    advisor, customer, priced
):
    response = advisor.post(f"{priced['path']}/approval-link")
    assert response.status_code == 200, response.text
    body = response.json()
    assert "durumunu buradan izleyebilirsiniz" in body["message"]
    token = body["url"].rsplit("/", 1)[1]
    view = customer.get(f"/api/public/links/{token}")
    assert view.status_code == 200
    assert view.json()["decision_open"] is False
    again = advisor.post(f"{priced['path']}/approval-link").json()
    assert again["url"] == body["url"]
    cancel = {"to_status": "cancelled", "reason": "Müşteri vazgeçti."}
    assert advisor.post(f"{priced['path']}/transitions", json=cancel).is_success
    assert advisor.post(f"{priced['path']}/approval-link").status_code == 409


def test_gecersiz_linkte_servis_adi_ve_telefonu_gorunur(customer, priced):
    contact = customer.get("/api/public/shop").json()
    assert contact == {"name": "Deneme Oto Servis", "phone": "2165550101"}


@pytest.mark.req("NFR-12")
def test_link_fotografi_yalniz_kendi_bulgusundan_ve_onbelleksiz(
    advisor, customer, factory, token, priced  # noqa: F811
):
    photo_id = priced["finding"]["photo_ids"][0]
    response = customer.get(f"/api/public/links/{token}/photos/{photo_id}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "private, no-store"
    with factory.begin() as session:
        intake_id = session.get(WorkOrder, priced["id"]).intake_id
        intake_photo = Photo(
            intake_id=intake_id,
            angle="front",
            data=b"on",
            size_bytes=2,
            created_at=advisor.app.state.clock.now(),
        )
        session.add(intake_photo)
        session.flush()
        intake_photo_id = intake_photo.id
    response = customer.get(f"/api/public/links/{token}/photos/{intake_photo_id}")
    assert response.status_code == 404


@pytest.mark.req("FR-13")
def test_telefonla_karar_3a(advisor, factory, token, priced):  # noqa: F811
    body = decision_body(priced, "approved", "deferred")
    phone = {
        "decisions": body["decisions"],
        "approver_name": "Deneme Müşteri",
        "offer_round": body["offer_round"],
    }
    response = advisor.post(f"{priced['path']}/phone-decision", json=phone)
    assert response.status_code == 200
    detail = response.json()
    assert detail["status"] == "in_progress"
    (record,) = detail["approvals"]
    assert (record["channel"], record["signed"]) == ("phone", False)
    assert record["recorded_by_name"] is not None
    with factory() as session:
        channels = set(session.scalars(select(LineItem.approval_channel)))
    assert channels == {"phone"}


@pytest.mark.req("FR-13")
def test_tekrarlanan_kalem_kimligi_reddedilir(advisor, token, priced):
    line = priced["lines"][0]["id"]
    phone = {
        "decisions": [
            {"line_id": line, "decision": "approved"},
            {"line_id": line, "decision": "deferred"},
        ],
        "approver_name": "Deneme Müşteri",
        "offer_round": priced["offer_round"],
    }
    response = advisor.post(f"{priced['path']}/phone-decision", json=phone)
    assert response.status_code == 400


@pytest.mark.req("BR-11")
def test_ek_iste_ayni_link_yeni_onerilerle_kullanilir_2b(
    advisor, customer, technician, factory, token, priced  # noqa: F811
):
    path = f"/api/public/links/{token}/decision"
    customer.post(path, json=decision_body(priced, "approved", "approved"))
    finding = priced["finding"]
    new = technician.post(
        f"/api/findings/{finding['id']}/lines",
        json={"kind": "labor", "description": "Disk tornalama", "quantity": "1"},
    ).json()["lines"][-1]
    assert price(advisor, {**new, "unit": "saat"}, "900").is_success
    again = advisor.post(f"{priced['path']}/approval-request").json()
    assert again["url"].endswith(token)
    view = customer.get(f"/api/public/links/{token}").json()
    assert view["decision_open"]
    proposed = [
        line["id"]
        for line in view["findings"][0]["lines"]
        if line["approval_status"] == "proposed"
    ]
    assert proposed == [new["id"]]
    assert count(factory, Finding) == 1
