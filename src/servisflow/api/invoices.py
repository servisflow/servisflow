"""Fatura yolları (UC-09, FR-18, FR-30, BR-20, BR-21, ADR-020).

Masa yoludur (`require_desk`). Alıcının TCKN'si ya da VKN'si yanıtlarda
maskelidir; maskesiz değer yalnız PDF ve UBL-TR belgesindedir (BR-20).
Gönderim test modundaki bağdaştırıcıya gider; bağdaştırıcı ağa çıkmaz.
"""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from servisflow.api.approvals import LinkKeyDep
from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    require_desk,
)
from servisflow.services import invoices
from servisflow.services.invoices import BuyerInput, InvoiceProvider, TestModeProvider

router = APIRouter(
    prefix="/api", tags=["invoices"], dependencies=[Depends(require_desk)]
)
public = APIRouter(prefix="/api/public", tags=["customer"])


def get_invoice_provider() -> InvoiceProvider:
    """Tek uygulama test modudur (ADR-020); testler bunu değiştirebilir."""
    return TestModeProvider()


ProviderDep = Annotated[InvoiceProvider, Depends(get_invoice_provider)]
InvoiceKind = Literal["e_fatura", "e_arsiv"]
InvoiceStatus = Literal["draft", "sent", "error"]


class BuyerIn(BaseModel):
    tax_id: str = Field(max_length=20)
    title: str = Field(max_length=300)
    tax_office: str | None = Field(default=None, max_length=200)


class CreateInvoiceIn(BaseModel):
    """Alıcı boşsa müşterinin kayıtlı fatura kimliği kullanılır."""

    buyer: BuyerIn | None = None


class BillingOut(BaseModel):
    tax_id_masked: str
    is_company: bool
    title: str
    tax_office: str | None


class InvoiceLineOut(BaseModel):
    description: str
    quantity_x100: int
    unit: str
    unit_price_kurus: int
    vat_rate: int
    net_kurus: int
    vat_kurus: int


class InvoiceOut(BaseModel):
    id: int
    work_order_id: int
    work_order_number: str
    plate: str
    plate_foreign: bool
    number: str
    ettn: str
    kind: InvoiceKind
    status: InvoiceStatus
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
    lines: list[InvoiceLineOut]


class InvoiceStateOut(BaseModel):
    invoice: InvoiceOut | None
    billing: BillingOut | None
    blocker: str | None


def _out(view: invoices.InvoiceView) -> InvoiceOut:
    lines = [
        InvoiceLineOut(
            description=line.description,
            quantity_x100=line.quantity_x100,
            unit=line.unit,
            unit_price_kurus=line.unit_price_kurus,
            vat_rate=line.vat_rate,
            net_kurus=line.net_kurus,
            vat_kurus=line.vat_kurus,
        )
        for line in view.lines
    ]
    return InvoiceOut(**(vars(view) | {"lines": lines}))


def _buyer(body: BuyerIn | None) -> BuyerInput | None:
    return body and BuyerInput(body.tax_id, body.title, body.tax_office)


def _state(state: invoices.InvoiceState) -> InvoiceStateOut:
    return InvoiceStateOut(
        invoice=state.invoice and _out(state.invoice),
        billing=state.billing and BillingOut(**vars(state.billing)),
        blocker=state.blocker,
    )


@router.get("/work-orders/{work_order_id}/invoice")
def invoice_state(
    work_order_id: RecordId, session: DbSession, actor: CurrentActor
) -> InvoiceStateOut:
    return _state(invoices.invoice_state(session, actor, work_order_id))


@router.post("/work-orders/{work_order_id}/invoice")
def create_invoice(
    work_order_id: RecordId,
    body: CreateInvoiceIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    provider: ProviderDep,
) -> InvoiceStateOut:
    invoices.create_invoice(
        session, clock, actor, work_order_id, provider, _buyer(body.buyer)
    )
    return _state(invoices.invoice_state(session, actor, work_order_id))


@router.get("/invoices")
def invoice_list(session: DbSession, actor: CurrentActor) -> list[InvoiceOut]:
    return [_out(view) for view in invoices.invoice_list(session, actor)]


@router.get("/invoices/{invoice_id}")
def invoice_detail(
    invoice_id: RecordId, session: DbSession, actor: CurrentActor
) -> InvoiceOut:
    return _out(invoices.invoice_view(session, actor, invoice_id))


@router.post("/invoices/{invoice_id}/correction")
def correct_invoice(
    invoice_id: RecordId,
    body: BuyerIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    provider: ProviderDep,
) -> InvoiceOut:
    invoices.correct_invoice(session, clock, actor, invoice_id, _buyer(body), provider)
    return _out(invoices.invoice_view(session, actor, invoice_id))


@router.post("/invoices/{invoice_id}/send")
def send_invoice(
    invoice_id: RecordId,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    provider: ProviderDep,
) -> InvoiceOut:
    invoices.send_invoice(session, clock, actor, invoice_id, provider)
    return _out(invoices.invoice_view(session, actor, invoice_id))


_NO_STORE = {"Cache-Control": "private, no-store"}


@router.get(
    "/invoices/{invoice_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def invoice_pdf(
    invoice_id: RecordId, session: DbSession, actor: CurrentActor
) -> Response:
    return Response(
        content=invoices.invoice_document(session, actor, invoice_id, "pdf"),
        media_type="application/pdf",
        headers=_NO_STORE,
    )


@router.get(
    "/invoices/{invoice_id}/ubl",
    response_class=Response,
    responses={200: {"content": {"application/xml": {}}}},
)
def invoice_ubl(
    invoice_id: RecordId, session: DbSession, actor: CurrentActor
) -> Response:
    return Response(
        content=invoices.invoice_document(session, actor, invoice_id, "xml"),
        media_type="application/xml",
        headers=_NO_STORE,
    )


@public.get(
    "/links/{token}/invoice",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def customer_invoice(
    token: str, session: DbSession, clock: ClockDep, link_key: LinkKeyDep
) -> Response:
    return Response(
        content=invoices.invoice_pdf_for_link(session, link_key, token, clock.now()),
        media_type="application/pdf",
        headers=_NO_STORE,
    )
