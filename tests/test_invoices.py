"""Fatura (UC-09; FR-18, FR-30; BR-20, BR-21; NFR-16, NFR-17; ADR-020).

Kimlik numarası denetimi, tür seçimi, numara, toplamın fiş toplamına eşitliği,
Hata ve düzeltme akışı, değişmezlik, maskeleme, UBL-TR belgesi, PDF ve müşteri
linki. Kişiler, kimlik numaraları ve tutarlar sentetiktir.
"""

import socket
from datetime import timedelta
from xml.etree import ElementTree as ET

import pytest
from factories import make_line, make_work_order
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_approvals import _status
from test_delivery import Ready, handover

from servisflow.repository.codes import Role
from servisflow.repository.models import ServiceSlip, ShopSettings, Staff
from servisflow.services import approvals, delivery, invoices
from servisflow.services.access import Actor
from servisflow.services.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.invoices import BuyerInput, TestModeProvider

pytestmark = pytest.mark.req("FR-18")

TCKN = "12345678950"  # sentetik, denetim basamakları tutar
REGISTERED_VKN = "4540536920"  # test modunun kayıtlı kullanıcı listesinde
REJECTED_TCKN = "10000000146"  # test modu bu alıcıya gönderimi reddeder
KEY = b"k" * 32
NS = {
    "": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}


def shop_settings(**changes):
    values = {
        "name": "Deneme Oto Servis",
        "phone": "2165550101",
        "address": "Deneme Mah. Örnek Sok. No: 1",
        "city_district": "Kadıköy, İstanbul",
        "hourly_rate_kurus": 150_000,
        "default_vat_rate": 20,
        "legal_name": "Deneme Otomotiv Ltd. Şti.",
        "tax_office": "Kadıköy",
        "vkn": "4540536920",
        "invoice_prefix": "SFA",
    }
    return ShopSettings(**(values | changes))


class Delivered(Ready):
    """Teslim edilmiş iş emri ve fatura bilgisi girilmiş servis."""

    def __init__(self, session, clock):
        super().__init__(session, clock)
        session.add(shop_settings())
        session.flush()
        self.close()
        self.provider = TestModeProvider()

    def create(self, buyer=BuyerInput(TCKN, "Deneme Müşteri")):
        return invoices.create_invoice(
            self.session, self.clock, self.actor, self.order.id, self.provider, buyer
        )

    def send(self, invoice):
        return invoices.send_invoice(
            self.session, self.clock, self.actor, invoice.id, self.provider
        )

    def slip(self):
        return (
            self.session.query(ServiceSlip).filter_by(work_order_id=self.order.id).one()
        )


@pytest.fixture
def done(session, clock):
    return Delivered(session, clock)


# --- Kimlik numaraları (BR-20) ------------------------------------------------


@pytest.mark.req("BR-20")
@pytest.mark.parametrize(
    "number, valid",
    [
        (TCKN, True),
        (REJECTED_TCKN, True),
        ("12345678951", False),  # son hane yanlış
        ("02345678950", False),  # ilk hane 0
        ("1234567895", False),  # 10 hane
        ("123456789501", False),  # 12 hane
        ("1234567895a", False),
    ],
)
def test_tckn_denetim_basamaklari(number, valid):
    assert invoices.valid_tckn(number) is valid


@pytest.mark.req("BR-20")
@pytest.mark.parametrize(
    "tax_id", ["12345678951", "4540536921", "123456789", "123456789012", ""]
)
def test_gecersiz_kimlik_alan_hatasi_alir(done, tax_id):
    with pytest.raises(ValidationError) as error:
        done.create(BuyerInput(tax_id, "Deneme Müşteri"))
    assert error.value.field == "tax_id"


@pytest.mark.req("BR-20")
def test_vkn_ile_vergi_dairesi_zorunlu(done):
    with pytest.raises(ValidationError) as error:
        done.create(BuyerInput(REGISTERED_VKN, "Deneme A.Ş."))
    assert error.value.field == "tax_office"


@pytest.mark.req("BR-20")
def test_numara_ekranda_maskeli(done):
    state = invoices.invoice_state(done.session, done.actor, done.order.id)
    assert state.billing is None
    done.create()
    state = invoices.invoice_state(done.session, done.actor, done.order.id)
    assert state.billing.tax_id_masked == "1••••••••50"
    assert state.invoice.buyer_tax_id_masked == "1••••••••50"
    assert TCKN not in repr(state)


# --- Oluşturma (BR-21, BR-29) -------------------------------------------------


@pytest.mark.req("BR-21")
@pytest.mark.req("NFR-16")
def test_fatura_toplami_fis_toplamina_esit_ve_onayli_kalemlerden(done):
    invoice = done.create()
    slip = done.slip()
    assert (invoice.total_net_kurus, invoice.total_vat_kurus, invoice.total_kurus) == (
        slip.total_net_kurus,
        slip.total_vat_kurus,
        slip.total_kurus,
    )
    lines = invoices.invoice_lines(done.session, invoice.id)
    assert [line.description for line in lines] == [
        done.labor.description,
        done.part.description,
    ]
    assert sum(line.net_kurus for line in lines) == slip.total_net_kurus
    assert sum(line.vat_kurus for line in lines) == slip.total_vat_kurus


@pytest.mark.req("BR-29")
def test_numara_onek_yil_ve_dokuz_haneli_sira(done, session, clock):
    first = done.create()
    assert first.number == f"SFA{clock.now().year}000000001"
    other = Ready(session, clock)
    other.close()
    second = invoices.create_invoice(
        session,
        clock,
        done.actor,
        other.order.id,
        done.provider,
        BuyerInput(TCKN, "Deneme Müşteri"),
    )
    assert second.number == f"SFA{clock.now().year}000000002"
    assert len({first.ettn, second.ettn}) == 2 and len(first.ettn) == 36


@pytest.mark.req("BR-21")
def test_kayitli_kullanici_e_fatura_degilse_e_arsiv(done, session, clock):
    assert done.create().kind == "e_arsiv"
    other = Ready(session, clock)
    other.close()
    invoice = invoices.create_invoice(
        session,
        clock,
        done.actor,
        other.order.id,
        done.provider,
        BuyerInput(REGISTERED_VKN, "Deneme A.Ş.", "Kadıköy"),
    )
    assert invoice.kind == "e_fatura"


@pytest.mark.req("BR-21")
def test_teslim_edilmemis_is_emrine_fatura_olusmaz(session, clock):
    ready = Ready(session, clock)
    session.add(shop_settings())
    with pytest.raises(ConflictError, match="teslim edilmiş"):
        invoices.create_invoice(
            session,
            clock,
            ready.actor,
            ready.order.id,
            TestModeProvider(),
            BuyerInput(TCKN, "Deneme Müşteri"),
        )


@pytest.mark.req("BR-21")
def test_ikinci_fatura_olusmaz(done):
    done.create()
    with pytest.raises(ConflictError, match="zaten"):
        done.create()


@pytest.mark.req("BR-29")
@pytest.mark.parametrize("field", ["invoice_prefix", "vkn", "legal_name", "tax_office"])
def test_servisin_fatura_bilgisi_eksikse_olusmaz(done, field):
    setattr(done.session.get(ShopSettings, 1), field, None)
    state = invoices.invoice_state(done.session, done.actor, done.order.id)
    assert state.blocker == invoices.SHOP_INCOMPLETE
    with pytest.raises(ConflictError, match="Ayarlar"):
        done.create()


@pytest.mark.req("BR-21")
def test_teknisyen_fatura_goremez(done):
    tech = Actor(done.tech.id, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        invoices.invoice_state(done.session, tech, done.order.id)


# --- Gönderim, Hata ve düzeltme (UC-09 7, 7a, 7b) -----------------------------


@pytest.mark.req("BR-21")
def test_gonderim_test_modunda_gonderildi(done):
    invoice = done.send(done.create())
    assert invoice.send_status == "sent"
    assert invoice.sent_at == done.clock.now()


@pytest.mark.req("BR-21")
def test_hata_duzeltilip_ayni_numarayla_yeniden_gonderilir(done):
    invoice = done.send(done.create(BuyerInput(REJECTED_TCKN, "Deneme Müşteri")))
    assert invoice.send_status == "error"
    assert invoice.error_message == TestModeProvider.REJECT_MESSAGE
    number, ettn = invoice.number, invoice.ettn
    invoices.correct_invoice(
        done.session,
        done.clock,
        done.actor,
        invoice.id,
        BuyerInput(TCKN, "Deneme Müşteri"),
        done.provider,
    )
    invoice = done.send(invoice)
    assert (invoice.send_status, invoice.error_message) == ("sent", None)
    assert (invoice.number, invoice.ettn) == (number, ettn)


@pytest.mark.req("BR-21")
def test_gonderilmis_fatura_degismez(done):
    invoice = done.send(done.create())
    with pytest.raises(ConflictError):
        done.send(invoice)
    with pytest.raises(ConflictError):
        invoices.correct_invoice(
            done.session,
            done.clock,
            done.actor,
            invoice.id,
            BuyerInput(REGISTERED_VKN, "Deneme A.Ş.", "Kadıköy"),
            done.provider,
        )


@pytest.mark.req("BR-16")
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE invoice SET total_kurus = 1 WHERE id = :id",
        "UPDATE invoice SET number = 'SFA2026999999999' WHERE id = :id",
        "UPDATE invoice SET send_status = 'draft' WHERE id = :id",
        "DELETE FROM invoice WHERE id = :id",
        "UPDATE invoice_line SET net_kurus = 1 WHERE invoice_id = :id",
        "DELETE FROM invoice_line WHERE invoice_id = :id",
    ],
)
def test_veritabani_gonderilmis_faturayi_reddeder(done, statement):
    invoice = done.send(done.create())
    with pytest.raises(DatabaseError, match="immutable"):
        done.session.execute(text(statement), {"id": invoice.id})


def test_test_modu_ag_baglantisi_acmaz(done, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("Test modu ağa bağlanmamalı (ADR-020, NFR-16).")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    assert done.send(done.create()).send_status == "sent"


# --- UBL-TR ve PDF ------------------------------------------------------------


@pytest.mark.req("NFR-16")
def test_ubl_tr_belgesi_zorunlu_alanlari_ve_toplamlari_tasir(done):
    invoice = done.create()
    root = ET.fromstring(invoices.invoice_xml(done.session, invoice))
    assert root.tag == "{%s}Invoice" % NS[""]

    def value(path):
        return root.find(path, NS).text

    assert value("cbc:CustomizationID") == "TR1.2"
    assert value("cbc:ProfileID") == "EARSIVFATURA"
    assert value("cbc:ID") == invoice.number
    assert value("cbc:UUID") == invoice.ettn
    customer = root.find("cac:AccountingCustomerParty/cac:Party", NS)
    identity = customer.find("cac:PartyIdentification/cbc:ID", NS)
    assert (identity.text, identity.get("schemeID")) == (TCKN, "TCKN")
    total = root.find("cac:LegalMonetaryTotal/cbc:PayableAmount", NS)
    assert total.get("currencyID") == "TRY"
    assert int(round(float(total.text) * 100)) == invoice.total_kurus
    lines = root.findall("cac:InvoiceLine", NS)
    assert len(lines) == int(value("cbc:LineCountNumeric")) == 2
    line_sum = sum(
        round(float(line.find("cbc:LineExtensionAmount", NS).text) * 100)
        for line in lines
    )
    assert line_sum == invoice.total_net_kurus


@pytest.mark.req("BR-20")
def test_pdf_maskesiz_numarayi_ve_turkce_harfleri_tasir(done):
    pdf = invoices.invoice_pdf(done.session, done.create())
    assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF")
    assert TCKN.encode() in pdf
    assert b"/Differences" in pdf and b"/scedilla" in pdf


# --- Müşteri linki (FR-30) ----------------------------------------------------


@pytest.mark.req("FR-30")
def test_linkte_fatura_yalniz_gonderilince_ve_30_gun_acik(session, clock):
    ready = Ready(session, clock)
    session.add(shop_settings())
    url = approvals.show_link(
        session, clock, ready.actor, ready.order.id, KEY, "https://servis.test"
    ).url
    token = url.rsplit("/", 1)[1]
    ready.close()
    done = Delivered.__new__(Delivered)
    done.__dict__.update(vars(ready), provider=TestModeProvider())
    invoice = done.create()
    view = approvals.customer_view(session, clock, KEY, token)
    assert view.invoice_ready is False
    with pytest.raises(NotFoundError):
        invoices.invoice_pdf_for_link(session, KEY, token, clock.now())
    done.send(invoice)
    assert approvals.customer_view(session, clock, KEY, token).invoice_ready
    pdf = invoices.invoice_pdf_for_link(session, KEY, token, clock.now())
    assert pdf.startswith(b"%PDF")
    later = clock.now() + timedelta(days=31)
    with pytest.raises(NotFoundError):
        invoices.invoice_pdf_for_link(session, KEY, token, later)


# --- API ------------------------------------------------------------------------


@pytest.fixture
def delivered_id(factory, clock):  # noqa: F811
    with factory.begin() as session:
        session.add(shop_settings())
        advisor = session.query(Staff).filter_by(username="danisman").one()
        order = make_work_order(session, clock, advisor)
        make_line(session, clock, order, "approved")
        _status(session, order, "ready")
        delivery.close_work_order(
            session, clock, Actor(advisor.id, Role.ADVISOR), order.id, handover()
        )
        return order.id


@pytest.fixture
def desk(factory, clock):  # noqa: F811
    return client_for(factory, clock, "danisman")


@pytest.mark.req("NFR-17")
def test_api_olustur_gonder_ve_yanitlarda_maskeli(desk, delivered_id):
    path = f"/api/work-orders/{delivered_id}/invoice"
    assert desk.get(path).json() == {"invoice": None, "billing": None, "blocker": None}
    created = desk.post(
        path, json={"buyer": {"tax_id": TCKN, "title": "Deneme Müşteri"}}
    )
    assert created.status_code == 200
    invoice = created.json()["invoice"]
    assert (invoice["status"], invoice["kind"]) == ("draft", "e_arsiv")
    sent = desk.post(f"/api/invoices/{invoice['id']}/send")
    assert sent.json()["status"] == "sent"
    listing = desk.get("/api/invoices")
    detail = desk.get(f"/api/invoices/{invoice['id']}")
    for response in (created, sent, listing, detail, desk.get(path)):
        assert response.status_code == 200
        assert TCKN not in response.text
    pdf = desk.get(f"/api/invoices/{invoice['id']}/pdf")
    assert pdf.headers["content-type"] == "application/pdf"
    assert TCKN.encode() in pdf.content
    ubl = desk.get(f"/api/invoices/{invoice['id']}/ubl")
    assert ubl.headers["content-type"].startswith("application/xml")


def test_api_kayitli_alici_ile_olusur_ve_gecersiz_kimlik_400(desk, delivered_id):
    path = f"/api/work-orders/{delivered_id}/invoice"
    bad = desk.post(path, json={"buyer": {"tax_id": "12345678951", "title": "X"}})
    assert bad.status_code == 400 and bad.json()["field"] == "tax_id"
    missing = desk.post(path, json={})
    assert missing.status_code == 400 and missing.json()["field"] == "tax_id"


@pytest.fixture
def technician(factory, clock):  # noqa: F811
    return client_for(factory, clock, "usta")


def test_api_teknisyen_fatura_yollarini_acamaz(technician, delivered_id):
    assert technician.get("/api/invoices").status_code == 403
    path = f"/api/work-orders/{delivered_id}/invoice"
    assert technician.get(path).status_code == 403
