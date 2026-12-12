"""Ek iş onayı yolları (UC-06; FR-11, FR-12, FR-13; ADR-011, ADR-013).

Personel yolları masa yoludur (`require_desk`). Müşteri yolları
`/api/public/links/{token}` altındadır, oturum istemez ve yalnız link
anahtarıyla çalışır (ADR-016). Bilinmeyen, iptal edilmiş ya da teslim
edilmiş iş emrinin anahtarı her yolda aynı 404 ve genel mesajı alır
(NFR-05). Karar gövdesindeki imza base64 kodlu PNG'dir; çözülmeyen imza
servisin imza hatasını alır. Anahtar adreste geçtiği için erişim günlüğünde
maskelenir (`main._MaskLinkTokens`).
"""

import binascii
from base64 import b64decode
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field, StrictBool

from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    begin_write,
    require_desk,
)
from servisflow.api.workorders import TEXT_LIMIT, WorkOrderOut, work_order_detail
from servisflow.services import approvals, shop
from servisflow.services.approvals import (
    ApprovalStatus,
    CustomerLine,
    DecisionOutcome,
    FindingColor,
    LineKind,
)
from servisflow.services.errors import ValidationError
from servisflow.services.payments import PaymentStatus
from servisflow.services.photos import SIGNATURE_INVALID
from servisflow.services.workflow import Status

desk = APIRouter(
    prefix="/api", tags=["approvals"], dependencies=[Depends(require_desk)]
)
public = APIRouter(prefix="/api/public", tags=["customer"])

# base64, 200 KB'lık PNG'nin kodlanmış hâlinden biraz büyük.
SIGNATURE_LIMIT = 300_000
MAX_DECISIONS = 200


def get_link_key(request: Request) -> bytes:
    """Uygulamanın link anahtarı; `build_app` `app.state.link_key`'e yazar."""
    return request.app.state.link_key


LinkKeyDep = Annotated[bytes, Depends(get_link_key)]


class DecisionIn(BaseModel):
    line_id: RecordId
    decision: Literal["approved", "deferred"]


class ApprovalRequestOut(BaseModel):
    url: str
    message: str
    whatsapp_url: str
    work_order: WorkOrderOut


class PhoneDecisionIn(BaseModel):
    decisions: list[DecisionIn] = Field(max_length=MAX_DECISIONS)
    approver_name: str = Field(max_length=TEXT_LIMIT)
    offer_round: RecordId  # pencerenin gösterdiği onay isteği turu (D6)


class CustomerDecisionIn(BaseModel):
    decisions: list[DecisionIn] = Field(max_length=MAX_DECISIONS)
    offer_round: RecordId  # sayfanın gösterdiği onay isteği turu (D6)
    approver_name: str = Field(max_length=TEXT_LIMIT)
    declaration_accepted: StrictBool
    signature_png_base64: str = Field(max_length=SIGNATURE_LIMIT)


class CustomerLineOut(BaseModel):
    id: int
    kind: LineKind
    description: str
    quantity_x100: int
    unit: str
    total_kurus: int  # KDV dahil
    approval_status: ApprovalStatus


class CustomerFindingOut(BaseModel):
    id: int
    color: FindingColor
    note: str | None
    photo_ids: list[int]
    lines: list[CustomerLineOut]


class CustomerViewOut(BaseModel):
    shop_name: str
    shop_phone: str | None
    shop_district: str | None
    owner_first_name: str
    plate: str
    plate_foreign: bool
    vehicle: str
    complaint: str
    accepted: list[CustomerLineOut]
    findings: list[CustomerFindingOut]
    other_lines: list[CustomerLineOut]
    decision_open: bool
    approved_total_kurus: int
    offer_round: int | None
    status: Status
    promised_at: datetime | None
    delivered_at: datetime | None
    next_service_km: int | None
    next_service_date: date | None
    paid_kurus: int
    balance_kurus: int
    payment_status: PaymentStatus
    invoice_ready: bool


class CustomerDecisionOut(BaseModel):
    outcome: DecisionOutcome
    view: CustomerViewOut


class ShopContactOut(BaseModel):
    """Geçersiz linkte gösterilen servis adı ve telefonu (UC-06 4a)."""

    name: str | None
    phone: str | None


def _decisions(items: list[DecisionIn]) -> dict[int, ApprovalStatus]:
    decisions = {item.line_id: ApprovalStatus(item.decision) for item in items}
    if len(decisions) != len(items):
        raise ValidationError(approvals.DECISIONS_INVALID)
    return decisions


def _signature(encoded: str) -> bytes:
    try:
        return b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValidationError(SIGNATURE_INVALID) from exc


def _line(line: CustomerLine) -> CustomerLineOut:
    return CustomerLineOut(**vars(line))


def _view(view: approvals.CustomerView) -> CustomerViewOut:
    values = vars(view) | {
        "accepted": [_line(line) for line in view.accepted],
        "other_lines": [_line(line) for line in view.other_lines],
        "findings": [
            CustomerFindingOut(
                **(vars(finding) | {"lines": [_line(x) for x in finding.lines]})
            )
            for finding in view.findings
        ],
    }
    return CustomerViewOut(**values)


@desk.post("/work-orders/{work_order_id}/approval-request")
def request_approval(
    work_order_id: RecordId,
    request: Request,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    link_key: LinkKeyDep,
) -> ApprovalRequestOut:
    prepared = approvals.request_approval(
        session, clock, actor, work_order_id, link_key, str(request.base_url)
    )
    return ApprovalRequestOut(
        url=prepared.url,
        message=prepared.message,
        whatsapp_url=prepared.whatsapp_url,
        work_order=work_order_detail(session, clock, actor, work_order_id),
    )


@desk.post("/work-orders/{work_order_id}/approval-link")
def show_link(
    work_order_id: RecordId,
    request: Request,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    link_key: LinkKeyDep,
) -> ApprovalRequestOut:
    """ "Durum linki": link yoksa üretilir; durum değişmez (FR-29)."""
    prepared = approvals.show_link(
        session, clock, actor, work_order_id, link_key, str(request.base_url)
    )
    return ApprovalRequestOut(
        url=prepared.url,
        message=prepared.message,
        whatsapp_url=prepared.whatsapp_url,
        work_order=work_order_detail(session, clock, actor, work_order_id),
    )


@desk.post("/work-orders/{work_order_id}/phone-decision")
def phone_decision(
    work_order_id: RecordId,
    body: PhoneDecisionIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> WorkOrderOut:
    approvals.record_phone_decision(
        session,
        clock,
        actor,
        work_order_id,
        _decisions(body.decisions),
        body.offer_round,
        body.approver_name,
    )
    return work_order_detail(session, clock, actor, work_order_id)


@public.get("/shop")
def shop_contact(session: DbSession) -> ShopContactOut:
    contact = shop.public_contact(session)
    return ShopContactOut(name=contact.name, phone=contact.phone)


@public.get("/links/{token}")
def customer_view(
    token: str, session: DbSession, clock: ClockDep, link_key: LinkKeyDep
) -> CustomerViewOut:
    return _view(approvals.customer_view(session, clock, link_key, token))


@public.post("/links/{token}/decision")
def customer_decision(
    token: str,
    body: CustomerDecisionIn,
    session: DbSession,
    clock: ClockDep,
    link_key: LinkKeyDep,
) -> CustomerDecisionOut:
    """Yazma kilidi yoldadır (`deps.LOCK_IN_ROUTE`): geçersiz link kilitsiz
    reddedilir, imza kilitten önce temizlenir."""
    approvals.open_link(session, link_key, token)
    signed = approvals.sign(
        body.approver_name,
        body.declaration_accepted,
        _signature(body.signature_png_base64),
    )
    begin_write(session)
    outcome = approvals.submit_customer_decision(
        session,
        clock,
        link_key,
        token,
        _decisions(body.decisions),
        body.offer_round,
        signed,
    )
    session.flush()
    return CustomerDecisionOut(
        outcome=outcome,
        view=_view(approvals.customer_view(session, clock, link_key, token)),
    )


@public.get(
    "/links/{token}/photos/{photo_id}",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}},
)
def customer_photo(
    token: str,
    photo_id: RecordId,
    session: DbSession,
    clock: ClockDep,
    link_key: LinkKeyDep,
) -> Response:
    return Response(
        content=approvals.photo_bytes_for_link(
            session, link_key, token, photo_id, clock.now()
        ),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, no-store"},
    )
