"""Fatura (UC-09, FR-18, BR-20, BR-21, ADR-020).

Fatura yalnız Teslim edildi durumundaki iş emrinin servis fişinden (onaylı
kalemler) üretilir; toplamı fiş toplamına eşittir. Tür, bağdaştırıcının
kayıtlı kullanıcı sorgusuyla seçilir (e-Fatura ya da e-Arşiv). Numara GİB
biçimidir ve taslak oluşurken atanır. Gönderim yalnız test modundadır:
`TestModeProvider` ağa çıkmaz. Alıcının TCKN'si ya da VKN'si ekranda ve API
yanıtında maskelidir; maskesiz değer yalnız UBL-TR belgesinde ve PDF'tedir.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from xml.etree import ElementTree as ET

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from servisflow.repository.models import (
    BillingParty,
    Customer,
    Invoice,
    InvoiceLine,
    LineItem,
    ServiceSlip,
    ShopSettings,
    Vehicle,
    WorkOrder,
)
from servisflow.services import pdf
from servisflow.services.access import Action, Actor, require
from servisflow.services.approvals import LINK_INVALID, open_link
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.shop import mask_vkn, valid_vkn
from servisflow.services.text import clean_text
from servisflow.services.vehicles import format_plate
from servisflow.services.workflow import Status
from servisflow.services.workorders import line_amounts

NOT_FOUND = "Fatura bulunamadı."
ORDER_NOT_FOUND = "İş emri bulunamadı."
NOT_DELIVERED = "Fatura yalnız teslim edilmiş iş emri için oluşturulur."
ALREADY_INVOICED = "Bu iş emrinin faturası zaten var."
SHOP_INCOMPLETE = (
    "Servisin fatura bilgisi eksik: unvan, VKN, vergi dairesi ve seri öneki"
    " Ayarlar'da girilmelidir."
)
TAX_ID_INVALID = "TCKN 11, VKN 10 haneli olmalı ve denetim basamağı tutmalıdır."
TAX_OFFICE_REQUIRED = "VKN ile faturada vergi dairesi zorunludur."
TITLE_INVALID = "Faturadaki ad ya da unvan 1–200 karakter olmalıdır."
SENT_LOCKED = "Gönderilmiş fatura değiştirilemez."
NO_PDF = "Faturanız hazırlanıyor."

KIND_LABELS = {"e_fatura": "e-Fatura", "e_arsiv": "e-Arşiv"}
STATUS_LABELS = {"draft": "Taslak", "sent": "Gönderildi (test)", "error": "Hata"}


# --- Kimlik numaraları (BR-20) ---------------------------------------------


def valid_tckn(number: str) -> bool:
    """TCKN'nin resmî denetim basamakları: 11 hane, ilk hane 0 değil."""
    if len(number) != 11 or not number.isdigit() or number[0] == "0":
        return False
    d = [int(ch) for ch in number]
    tenth = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    return tenth == d[9] and sum(d[:10]) % 10 == d[10]


def mask_tax_id(number: str) -> str:
    """İlk hane ve son iki hane açık (BR-20): 1•••••••••24."""
    return mask_vkn(number)


def _tax_id(raw: str) -> str:
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if len(digits) == 11 and valid_tckn(digits):
        return digits
    if len(digits) == 10 and valid_vkn(digits):
        return digits
    raise ValidationError(TAX_ID_INVALID, field="tax_id")


# --- Bağdaştırıcı (ADR-020) -------------------------------------------------


@dataclass(frozen=True)
class SendResult:
    ok: bool
    message: str | None = None


class InvoiceProvider(Protocol):
    def is_registered_user(self, tax_id: str) -> bool: ...

    def send(self, document: bytes) -> SendResult: ...


class TestModeProvider:
    """Test modu: ağa çıkmaz (ADR-020, NFR-16). Listeler sentetiktir.

    `REGISTERED` GİB kayıtlı kullanıcı listesinin yerini tutar. `REJECTED`
    deki alıcıya gönderim Hata döner; Hata ve düzeltme akışı (UC-09 7a)
    böyle denenir.
    """

    REGISTERED = frozenset({"4540536920"})
    REJECTED = frozenset({"10000000146"})
    REJECT_MESSAGE = "Alıcının kimlik numarası doğrulanamadı (test modu)."

    def is_registered_user(self, tax_id: str) -> bool:
        return tax_id in self.REGISTERED

    def send(self, document: bytes) -> SendResult:
        buyer = ET.fromstring(document).find(
            "cac:AccountingCustomerParty/cac:Party/cac:PartyIdentification/cbc:ID",
            _NS,
        )
        if buyer is None or buyer.text in self.REJECTED:
            return SendResult(ok=False, message=self.REJECT_MESSAGE)
        return SendResult(ok=True)


# --- Alıcı -------------------------------------------------------------------


@dataclass(frozen=True)
class BuyerInput:
    tax_id: str
    title: str
    tax_office: str | None = None


def _customer_of(session: Session, work_order: WorkOrder) -> Customer:
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    return session.get(Customer, vehicle.customer_id)


def save_billing(
    session: Session, clock: Clock, actor: Actor, customer_id: int, buyer: BuyerInput
) -> BillingParty:
    """Müşterinin fatura kimliği (BR-20); VKN'de vergi dairesi zorunlu."""
    require(actor, Action.ISSUE_INVOICE)
    if session.get(Customer, customer_id) is None:
        raise NotFoundError("Müşteri bulunamadı.")
    tax_id = _tax_id(buyer.tax_id)
    try:
        title = clean_text(buyer.title, 1, 200, TITLE_INVALID, collapse=True)
    except ValidationError as error:
        raise ValidationError(str(error), field="title") from None
    office = None
    if buyer.tax_office and not buyer.tax_office.isspace():
        office = clean_text(
            buyer.tax_office, 1, 100, TAX_OFFICE_REQUIRED, collapse=True
        )
    if len(tax_id) == 10 and office is None:
        raise ValidationError(TAX_OFFICE_REQUIRED, field="tax_office")
    party = session.scalar(
        select(BillingParty).where(BillingParty.customer_id == customer_id)
    )
    if party is None:
        party = BillingParty(customer_id=customer_id)
        session.add(party)
    party.tax_id, party.title, party.tax_office = tax_id, title, office
    party.updated_at = clock.now()
    session.flush()
    return party


def billing_of(session: Session, customer_id: int) -> BillingParty | None:
    return session.scalar(
        select(BillingParty).where(BillingParty.customer_id == customer_id)
    )


# --- Oluşturma ----------------------------------------------------------------


def _shop(session: Session) -> ShopSettings:
    shop = session.get(ShopSettings, 1)
    required = shop and (
        shop.legal_name,
        shop.vkn,
        shop.tax_office,
        shop.invoice_prefix,
    )
    if not required or not all(required):
        raise ConflictError(SHOP_INCOMPLETE)
    return shop


def _next_number(session: Session, prefix: str, year: int) -> str:
    """Seri öneki, yıl ve 9 haneli sıra; yazma kilidi altında artar."""
    head = f"{prefix}{year}"
    last = session.scalar(
        select(func.max(Invoice.number)).where(Invoice.number.like(f"{head}%"))
    )
    sequence = int(last[len(head) :]) + 1 if last else 1
    return f"{head}{sequence:09d}"


def _kind(provider: InvoiceProvider, tax_id: str) -> str:
    return "e_fatura" if provider.is_registered_user(tax_id) else "e_arsiv"


def _approved_lines(session: Session, work_order_id: int) -> list[LineItem]:
    lines = session.scalars(
        select(LineItem)
        .where(LineItem.work_order_id == work_order_id)
        .order_by(LineItem.created_at, LineItem.id)
    )
    return [line for line in lines if line.approval_status == "approved"]


def create_invoice(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    provider: InvoiceProvider,
    buyer: BuyerInput | None = None,
) -> Invoice:
    """Taslak fatura (UC-09 4–6; BR-21)."""
    require(actor, Action.ISSUE_INVOICE)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(ORDER_NOT_FOUND)
    if work_order.status != Status.DELIVERED:
        raise ConflictError(NOT_DELIVERED)
    if session.scalar(select(Invoice.id).where(Invoice.work_order_id == work_order_id)):
        raise ConflictError(ALREADY_INVOICED)
    shop = _shop(session)
    customer = _customer_of(session, work_order)
    if buyer is not None:
        save_billing(session, clock, actor, customer.id, buyer)
    party = billing_of(session, customer.id)
    if party is None:
        raise ValidationError(TAX_ID_INVALID, field="tax_id")
    slip = session.scalar(
        select(ServiceSlip).where(ServiceSlip.work_order_id == work_order_id)
    )
    now = clock.now()
    invoice = Invoice(
        work_order_id=work_order_id,
        number=_next_number(
            session, shop.invoice_prefix, now.astimezone(ISTANBUL).year
        ),
        ettn=str(uuid.uuid4()),
        kind=_kind(provider, party.tax_id),
        send_status="draft",
        seller_name=shop.legal_name,
        seller_vkn=shop.vkn,
        seller_tax_office=shop.tax_office,
        seller_address=", ".join(filter(None, (shop.address, shop.city_district))),
        buyer_name=party.title,
        buyer_tax_id=party.tax_id,
        buyer_tax_office=party.tax_office,
        total_net_kurus=slip.total_net_kurus,
        total_vat_kurus=slip.total_vat_kurus,
        total_kurus=slip.total_kurus,
        issued_at=now,
        created_by_id=actor.staff_id,
    )
    session.add(invoice)
    session.flush()
    for line in _approved_lines(session, work_order_id):
        amounts = line_amounts(line)
        session.add(
            InvoiceLine(
                invoice_id=invoice.id,
                description=line.description,
                quantity_x100=line.quantity_x100,
                unit=line.unit,
                unit_price_kurus=line.unit_price_kurus,
                vat_rate=line.vat_rate,
                net_kurus=amounts.net_kurus,
                vat_kurus=amounts.vat_kurus,
            )
        )
    session.flush()
    return invoice


def correct_invoice(
    session: Session,
    clock: Clock,
    actor: Actor,
    invoice_id: int,
    buyer: BuyerInput,
    provider: InvoiceProvider,
) -> Invoice:
    """Taslak ya da Hata'daki faturanın alıcısını düzeltir (UC-09 7a).

    Numara, ETTN ve tutarlar değişmez; tür yeni alıcıya göre yeniden seçilir.
    """
    require(actor, Action.ISSUE_INVOICE)
    invoice = _invoice(session, invoice_id)
    if invoice.send_status == "sent":
        raise ConflictError(SENT_LOCKED)
    customer = _customer_of(session, session.get(WorkOrder, invoice.work_order_id))
    party = save_billing(session, clock, actor, customer.id, buyer)
    invoice.buyer_name, invoice.buyer_tax_id = party.title, party.tax_id
    invoice.buyer_tax_office = party.tax_office
    invoice.kind = _kind(provider, party.tax_id)
    session.flush()
    return invoice


def send_invoice(
    session: Session,
    clock: Clock,
    actor: Actor,
    invoice_id: int,
    provider: InvoiceProvider,
) -> Invoice:
    """Test modunda gönderim: Gönderildi (test) ya da Hata (UC-09 7, 7a, 7b)."""
    require(actor, Action.ISSUE_INVOICE)
    invoice = _invoice(session, invoice_id)
    if invoice.send_status == "sent":
        raise ConflictError(SENT_LOCKED)
    result = provider.send(invoice_xml(session, invoice))
    if result.ok:
        invoice.send_status, invoice.sent_at, invoice.error_message = (
            "sent",
            clock.now(),
            None,
        )
    else:
        invoice.send_status, invoice.error_message = (
            "error",
            (result.message or "Hata")[:500],
        )
    session.flush()
    return invoice


# --- Okuma --------------------------------------------------------------------


def _invoice(session: Session, invoice_id: int) -> Invoice:
    invoice = session.get(Invoice, invoice_id)
    if invoice is None:
        raise NotFoundError(NOT_FOUND)
    return invoice


def invoice_lines(session: Session, invoice_id: int) -> list[InvoiceLine]:
    return list(
        session.scalars(
            select(InvoiceLine)
            .where(InvoiceLine.invoice_id == invoice_id)
            .order_by(InvoiceLine.id)
        )
    )


def invoice_for_order(session: Session, work_order_id: int) -> Invoice | None:
    return session.scalar(select(Invoice).where(Invoice.work_order_id == work_order_id))


@dataclass(frozen=True)
class BillingView:
    """Kayıtlı fatura kimliği; numara maskeli (BR-20)."""

    tax_id_masked: str
    is_company: bool
    title: str
    tax_office: str | None


@dataclass(frozen=True)
class InvoiceView:
    """Faturanın personele görünen hâli; alıcı numarası maskeli (BR-20)."""

    id: int
    work_order_id: int
    work_order_number: str
    plate: str
    plate_foreign: bool
    number: str
    ettn: str
    kind: str
    status: str
    seller_name: str
    buyer_name: str
    buyer_tax_id_masked: str
    buyer_tax_office: str | None
    total_net_kurus: int
    total_vat_kurus: int
    total_kurus: int
    issued_at: datetime
    sent_at: datetime | None
    error_message: str | None
    lines: list[InvoiceLine]


@dataclass(frozen=True)
class InvoiceState:
    """İş emrinin fatura kartı: fatura, kayıtlı alıcı ve oluşturmayı engelleyen
    neden (UC-09 4, 4b)."""

    invoice: InvoiceView | None
    billing: BillingView | None
    blocker: str | None


def _billing_view(party: BillingParty | None) -> BillingView | None:
    if party is None:
        return None
    return BillingView(
        tax_id_masked=mask_tax_id(party.tax_id),
        is_company=len(party.tax_id) == 10,
        title=party.title,
        tax_office=party.tax_office,
    )


def _view(session: Session, invoice: Invoice, with_lines: bool = True) -> InvoiceView:
    work_order = session.get(WorkOrder, invoice.work_order_id)
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    return InvoiceView(
        id=invoice.id,
        work_order_id=work_order.id,
        work_order_number=work_order.number,
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        number=invoice.number,
        ettn=invoice.ettn,
        kind=invoice.kind,
        status=invoice.send_status,
        seller_name=invoice.seller_name,
        buyer_name=invoice.buyer_name,
        buyer_tax_id_masked=mask_tax_id(invoice.buyer_tax_id),
        buyer_tax_office=invoice.buyer_tax_office,
        total_net_kurus=invoice.total_net_kurus,
        total_vat_kurus=invoice.total_vat_kurus,
        total_kurus=invoice.total_kurus,
        issued_at=invoice.issued_at,
        sent_at=invoice.sent_at,
        error_message=invoice.error_message,
        lines=invoice_lines(session, invoice.id) if with_lines else [],
    )


def invoice_view(session: Session, actor: Actor, invoice_id: int) -> InvoiceView:
    """S13 Fatura detayı."""
    require(actor, Action.ISSUE_INVOICE)
    return _view(session, _invoice(session, invoice_id))


def invoice_document(
    session: Session, actor: Actor, invoice_id: int, kind: str
) -> bytes:
    """Faturanın PDF'i ya da UBL-TR belgesi; maskesiz numara yalnız bunlarda."""
    require(actor, Action.ISSUE_INVOICE)
    invoice = _invoice(session, invoice_id)
    return (
        invoice_pdf(session, invoice)
        if kind == "pdf"
        else invoice_xml(session, invoice)
    )


def invoice_state(session: Session, actor: Actor, work_order_id: int) -> InvoiceState:
    """Teslim ekranındaki fatura kartı (UC-09 4)."""
    require(actor, Action.ISSUE_INVOICE)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(ORDER_NOT_FOUND)
    invoice = invoice_for_order(session, work_order_id)
    party = billing_of(session, _customer_of(session, work_order).id)
    blocker = None
    if invoice is None and work_order.status != Status.DELIVERED:
        blocker = NOT_DELIVERED
    elif invoice is None:
        try:
            _shop(session)
        except ConflictError as error:
            blocker = str(error)
    return InvoiceState(
        invoice=invoice and _view(session, invoice),
        billing=_billing_view(party),
        blocker=blocker,
    )


def invoice_list(session: Session, actor: Actor) -> list[InvoiceView]:
    """S13: faturalar, en yeni önce."""
    require(actor, Action.ISSUE_INVOICE)
    invoices = session.scalars(
        select(Invoice).order_by(Invoice.issued_at.desc(), Invoice.id.desc())
    )
    return [_view(session, invoice, with_lines=False) for invoice in invoices]


# --- UBL-TR ve PDF ------------------------------------------------------------

_NS = {
    "": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}
for _prefix, _uri in _NS.items():
    ET.register_namespace(_prefix, _uri)


def _tl(kurus: int) -> str:
    return str(Decimal(kurus) / 100)


def _el(parent: ET.Element, tag: str, text: str | None = None, **attrs) -> ET.Element:
    prefix, name = tag.split(":")
    element = ET.SubElement(parent, f"{{{_NS[prefix]}}}{name}", attrs)
    if text is not None:
        element.text = text
    return element


def _party(parent: ET.Element, tax_id: str, name: str, office: str | None) -> None:
    party = _el(parent, "cac:Party")
    scheme = "TCKN" if len(tax_id) == 11 else "VKN"
    _el(_el(party, "cac:PartyIdentification"), "cbc:ID", tax_id, schemeID=scheme)
    _el(_el(party, "cac:PartyName"), "cbc:Name", name)
    if office:
        scheme_el = _el(party, "cac:PartyTaxScheme")
        _el(_el(scheme_el, "cac:TaxScheme"), "cbc:Name", office)


def _tax_subtotals(parent: ET.Element, lines: list[InvoiceLine]) -> None:
    rates: dict[int, list[int]] = {}
    for line in lines:
        net_vat = rates.setdefault(line.vat_rate, [0, 0])
        net_vat[0] += line.net_kurus
        net_vat[1] += line.vat_kurus
    for rate, (net, vat) in sorted(rates.items()):
        sub = _el(parent, "cac:TaxSubtotal")
        _el(sub, "cbc:TaxableAmount", _tl(net), currencyID="TRY")
        _el(sub, "cbc:TaxAmount", _tl(vat), currencyID="TRY")
        _el(sub, "cbc:Percent", str(rate))
        scheme = _el(_el(sub, "cac:TaxCategory"), "cac:TaxScheme")
        _el(scheme, "cbc:Name", "KDV")
        _el(scheme, "cbc:TaxTypeCode", "0015")


def invoice_xml(session: Session, invoice: Invoice) -> bytes:
    """UBL-TR 1.2 (UBL 2.1) belgesi; tutarlar TL, nokta ondalıklı."""
    lines = invoice_lines(session, invoice.id)
    issued = invoice.issued_at.astimezone(ISTANBUL)
    root = ET.Element(f"{{{_NS['']}}}Invoice")
    for tag, value in (
        ("cbc:UBLVersionID", "2.1"),
        ("cbc:CustomizationID", "TR1.2"),
        (
            "cbc:ProfileID",
            "TEMELFATURA" if invoice.kind == "e_fatura" else "EARSIVFATURA",
        ),
        ("cbc:ID", invoice.number),
        ("cbc:CopyIndicator", "false"),
        ("cbc:UUID", invoice.ettn),
        ("cbc:IssueDate", issued.date().isoformat()),
        ("cbc:IssueTime", issued.strftime("%H:%M:%S")),
        ("cbc:InvoiceTypeCode", "SATIS"),
        ("cbc:DocumentCurrencyCode", "TRY"),
        ("cbc:LineCountNumeric", str(len(lines))),
    ):
        _el(root, tag, value)
    _party(
        _el(root, "cac:AccountingSupplierParty"),
        invoice.seller_vkn,
        invoice.seller_name,
        invoice.seller_tax_office,
    )
    _party(
        _el(root, "cac:AccountingCustomerParty"),
        invoice.buyer_tax_id,
        invoice.buyer_name,
        invoice.buyer_tax_office,
    )
    tax_total = _el(root, "cac:TaxTotal")
    _el(tax_total, "cbc:TaxAmount", _tl(invoice.total_vat_kurus), currencyID="TRY")
    _tax_subtotals(tax_total, lines)
    monetary = _el(root, "cac:LegalMonetaryTotal")
    for tag, kurus in (
        ("cbc:LineExtensionAmount", invoice.total_net_kurus),
        ("cbc:TaxExclusiveAmount", invoice.total_net_kurus),
        ("cbc:TaxInclusiveAmount", invoice.total_kurus),
        ("cbc:PayableAmount", invoice.total_kurus),
    ):
        _el(monetary, tag, _tl(kurus), currencyID="TRY")
    for index, line in enumerate(lines, 1):
        item = _el(root, "cac:InvoiceLine")
        _el(item, "cbc:ID", str(index))
        _el(
            item,
            "cbc:InvoicedQuantity",
            str(Decimal(line.quantity_x100) / 100),
            unitCode="C62",
        )
        _el(item, "cbc:LineExtensionAmount", _tl(line.net_kurus), currencyID="TRY")
        line_tax = _el(item, "cac:TaxTotal")
        _el(line_tax, "cbc:TaxAmount", _tl(line.vat_kurus), currencyID="TRY")
        _tax_subtotals(line_tax, [line])
        _el(_el(item, "cac:Item"), "cbc:Name", line.description)
        _el(
            _el(item, "cac:Price"),
            "cbc:PriceAmount",
            _tl(line.unit_price_kurus),
            currencyID="TRY",
        )
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _money(kurus: int) -> str:
    whole, cents = divmod(kurus, 100)
    return f"{whole:,}".replace(",", ".") + f",{cents:02d} TL"


def invoice_pdf(session: Session, invoice: Invoice) -> bytes:
    """Faturanın PDF'i: aynı veriden (ADR-020)."""
    lines = invoice_lines(session, invoice.id)
    issued = invoice.issued_at.astimezone(ISTANBUL)
    texts = [
        pdf.Text(40, 790, invoice.seller_name, 14, bold=True),
        pdf.Text(
            40, 772, f"VKN {invoice.seller_vkn} · {invoice.seller_tax_office} V.D.", 9
        ),
        pdf.Text(40, 760, invoice.seller_address, 9),
        pdf.Text(555, 790, KIND_LABELS[invoice.kind], 14, bold=True, align_right=True),
        pdf.Text(555, 772, f"No: {invoice.number}", 9, align_right=True),
        pdf.Text(555, 760, f"Tarih: {issued:%d.%m.%Y %H:%M}", 9, align_right=True),
        pdf.Text(555, 748, f"ETTN: {invoice.ettn}", 7, align_right=True),
        pdf.Text(40, 720, "Alıcı", 10, bold=True),
        pdf.Text(40, 706, invoice.buyer_name, 10),
        pdf.Text(
            40,
            694,
            ("TCKN " if len(invoice.buyer_tax_id) == 11 else "VKN ")
            + invoice.buyer_tax_id
            + (
                f" · {invoice.buyer_tax_office} V.D."
                if invoice.buyer_tax_office
                else ""
            ),
            9,
        ),
        pdf.Text(40, 660, "Açıklama", 9, bold=True),
        pdf.Text(330, 660, "Miktar", 9, bold=True, align_right=True),
        pdf.Text(410, 660, "Birim fiyat", 9, bold=True, align_right=True),
        pdf.Text(460, 660, "KDV", 9, bold=True, align_right=True),
        pdf.Text(555, 660, "Tutar", 9, bold=True, align_right=True),
    ]
    y = 642
    for line in lines:
        quantity = f"{Decimal(line.quantity_x100) / 100:g} {line.unit}".replace(
            ".", ","
        )
        texts += [
            pdf.Text(40, y, line.description[:48], 9),
            pdf.Text(330, y, quantity, 9, align_right=True),
            pdf.Text(410, y, _money(line.unit_price_kurus), 9, align_right=True),
            pdf.Text(460, y, f"%{line.vat_rate}", 9, align_right=True),
            pdf.Text(555, y, _money(line.net_kurus), 9, align_right=True),
        ]
        y -= 16
    y -= 10
    for label, kurus, bold in (
        ("Mal ve hizmet toplamı", invoice.total_net_kurus, False),
        ("KDV", invoice.total_vat_kurus, False),
        ("Ödenecek tutar", invoice.total_kurus, True),
    ):
        texts += [
            pdf.Text(410, y, label, 10, bold=bold, align_right=True),
            pdf.Text(555, y, _money(kurus), 10, bold=bold, align_right=True),
        ]
        y -= 16
    texts.append(
        pdf.Text(40, 40, "Test modu: bu belge GİB'e gönderilmemiştir (ADR-020).", 8)
    )
    return pdf.render(texts, f"Fatura {invoice.number}")


def invoice_pdf_for_link(
    session: Session, link_key: bytes, token: str, now: datetime
) -> bytes:
    """Müşteri linkinden fatura PDF'i (FR-30): yalnız gönderilmiş fatura.

    Bilinmeyen anahtar, süresi geçmiş link ve faturasız iş emri aynı mesajı
    alır (NFR-05).
    """
    work_order = open_link(session, link_key, token, now)
    invoice = invoice_for_order(session, work_order.id)
    if invoice is None or invoice.send_status != "sent":
        raise NotFoundError(LINK_INVALID)
    return invoice_pdf(session, invoice)
