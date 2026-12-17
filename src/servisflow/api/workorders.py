"""İş emri, kalem, durum ve pano yolları (UC-04; FR-06, FR-07, FR-08).

Durumu değiştiren her yol iş emrinin güncel detayını döner; ön yüz ikinci
bir istek atmadan ekranı yeniler. Tutarlar kuruş, birim fiyat girdisi tam
TL'dir (ADR-003). Söz verilen zaman saat dilimsiz gelirse İstanbul saatidir.
"""

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StrictBool, StrictInt

from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    require_desk,
)
from servisflow.services import approvals, lists, workorders
from servisflow.services.payments import PaymentStatus
from servisflow.services.findings import FindingColor, FindingView
from servisflow.services.money import Amounts
from servisflow.services.vehicles import format_plate
from servisflow.services.workorders import (
    ApprovalChannel,
    ApprovalStatus,
    LineInput,
    LineKind,
    Status,
)

# Bu dosyadaki her yol masa yoludur; teknisyenin yolları `api/jobs.py`dedir.
router = APIRouter(
    prefix="/api", tags=["work-orders"], dependencies=[Depends(require_desk)]
)

# Asıl uzunluk kuralları servis katmanındadır; bu sınırlar aşırı büyük alanı keser.
TEXT_LIMIT = 400


class AmountsOut(BaseModel):
    net_kurus: int
    vat_kurus: int
    total_kurus: int


class LineOut(BaseModel):
    id: int
    finding_id: int | None  # teknisyenin bulguya bağlı önerisi
    kind: LineKind
    description: str
    quantity_x100: int
    unit: str
    unit_price_kurus: int | None
    vat_rate: int
    approval_status: ApprovalStatus
    approval_channel: ApprovalChannel | None
    amounts: AmountsOut | None  # fiyatsız öneride boş


class TotalsOut(BaseModel):
    approved: AmountsOut  # iş emri toplamı
    proposed: AmountsOut
    deferred: AmountsOut
    unpriced: int


class FindingOut(BaseModel):
    """Bulgu: renk, not, kaydeden ve fotoğraf kimlikleri (FR-10, BR-13)."""

    id: int
    color: FindingColor
    note: str | None
    staff_name: str
    created_at: datetime
    photo_ids: list[int]
    check_item_name: str | None = None


class HistoryOut(BaseModel):
    from_status: Status | None
    to_status: Status
    changed_at: datetime
    staff_name: str | None  # boşsa geçişi sistem yaptı
    reason: str | None


class DefaultsOut(BaseModel):
    """Servis ayarındaki varsayılanlar; ayar kaydedilmediyse boş."""

    hourly_rate_try: int | None
    vat_rate: int | None


class ApprovalRecordOut(BaseModel):
    """Onay kaydı: kanal, karar veren, onaylanan toplam (KDV dahil, anlık
    kopya), telefonla kaydeden danışman ve imza var mı (FR-12, FR-13)."""

    id: int
    channel: ApprovalChannel
    approver_name: str
    approved_total_kurus: int
    recorded_by_name: str | None
    signed: bool
    decided_at: datetime


class WorkOrderOut(BaseModel):
    id: int
    number: str
    status: Status
    opened_at: datetime
    closed_at: datetime | None
    cancel_reason: str | None
    promised_at: datetime | None
    late: bool
    vehicle_id: int
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    owner_name: str
    advisor_name: str
    technician_id: int | None
    technician_name: str | None
    findings: list[FindingOut]
    lines: list[LineOut]
    totals: TotalsOut
    history: list[HistoryOut]
    transitions: list[Status]
    lines_open: bool
    offer_round: int | None  # onay isteğinin turu; telefon kararı bunu gönderir
    has_approval_link: bool  # müşteri linki var ("Linki göster")
    defaults: DefaultsOut
    approvals: list[ApprovalRecordOut]  # müşteri kararı kayıtları (FR-12, FR-13)


class BoardCardOut(BaseModel):
    work_order_id: int
    number: str
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    technician_name: str | None
    promised_at: datetime | None
    late: bool
    # Danışman panosunun ekleri (FR-24); fiyatsız panoda yoktur.
    customer_name: str
    approved_total_kurus: int
    payment_status: PaymentStatus
    proposed_count: int
    link_sent: bool
    link_opened_at: datetime | None


class BoardColumnOut(BaseModel):
    status: Status
    cards: list[BoardCardOut]


class BoardOut(BaseModel):
    columns: list[BoardColumnOut]


class TechnicianOut(BaseModel):
    id: int
    full_name: str


class AssignIn(BaseModel):
    technician_id: RecordId
    promised_at: datetime
    needs_diagnosis: StrictBool


class ScheduleIn(BaseModel):
    technician_id: RecordId
    promised_at: datetime


class LineIn(BaseModel):
    kind: LineKind
    description: str = Field(max_length=TEXT_LIMIT)
    quantity: Decimal
    unit: str | None = Field(default=None, max_length=TEXT_LIMIT)
    unit_price_try: Decimal
    vat_rate: StrictInt

    def to_input(self) -> LineInput:
        return LineInput(
            kind=self.kind,
            description=self.description,
            quantity=self.quantity,
            unit=self.unit,
            unit_price_try=self.unit_price_try,
            vat_rate=self.vat_rate,
        )


class TransitionIn(BaseModel):
    to_status: Status
    reason: str | None = Field(default=None, max_length=TEXT_LIMIT)


def _amounts(amounts: Amounts | None) -> AmountsOut | None:
    if amounts is None:
        return None
    return AmountsOut(
        net_kurus=amounts.net_kurus,
        vat_kurus=amounts.vat_kurus,
        total_kurus=amounts.total_kurus,
    )


def finding_out(view: FindingView) -> FindingOut:
    return FindingOut(**vars(view))


def line_out(view: workorders.LineView) -> LineOut:
    line = view.line
    return LineOut(
        id=line.id,
        finding_id=line.finding_id,
        kind=LineKind(line.kind),
        description=line.description,
        quantity_x100=line.quantity_x100,
        unit=line.unit,
        unit_price_kurus=line.unit_price_kurus,
        vat_rate=line.vat_rate,
        approval_status=ApprovalStatus(line.approval_status),
        approval_channel=line.approval_channel,
        amounts=_amounts(view.amounts),
    )


def _defaults(settings) -> DefaultsOut:
    if settings is None:
        return DefaultsOut(hourly_rate_try=None, vat_rate=None)
    return DefaultsOut(
        hourly_rate_try=settings.hourly_rate_kurus // 100,
        vat_rate=settings.default_vat_rate,
    )


def _out(view: workorders.WorkOrderView, records) -> WorkOrderOut:
    work_order, vehicle, totals = view.work_order, view.vehicle, view.totals
    return WorkOrderOut(
        id=work_order.id,
        number=work_order.number,
        status=Status(work_order.status),
        opened_at=work_order.opened_at,
        closed_at=work_order.closed_at,
        cancel_reason=work_order.cancel_reason,
        promised_at=work_order.promised_at,
        late=view.late,
        vehicle_id=vehicle.id,
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        brand=vehicle.brand,
        model=vehicle.model,
        model_year=vehicle.model_year,
        owner_name=view.owner_name,
        advisor_name=view.advisor_name,
        technician_id=work_order.technician_id,
        technician_name=view.technician_name,
        findings=[finding_out(finding) for finding in view.findings],
        lines=[line_out(line) for line in view.lines],
        totals=TotalsOut(
            approved=_amounts(totals.approved),
            proposed=_amounts(totals.proposed),
            deferred=_amounts(totals.deferred),
            unpriced=totals.unpriced,
        ),
        history=[HistoryOut(**vars(entry)) for entry in view.history],
        transitions=view.transitions,
        lines_open=view.lines_open,
        offer_round=view.offer_round,
        has_approval_link=view.has_approval_link,
        defaults=_defaults(view.settings),
        approvals=[ApprovalRecordOut(**vars(record)) for record in records],
    )


def work_order_detail(session, clock, actor, work_order_id: int) -> WorkOrderOut:
    """Durumu değiştiren her yolun yanıtı: iş emrinin güncel detayı."""
    session.flush()
    view = workorders.work_order_view(session, clock, actor, work_order_id)
    return _out(view, approvals.approval_records(session, actor, work_order_id))


@router.get("/board")
def board(session: DbSession, clock: ClockDep, actor: CurrentActor) -> BoardOut:
    columns = workorders.board(session, clock, actor)
    ids = [card.work_order_id for cards in columns.values() for card in cards]
    extras = lists.board_extras(session, actor, ids)
    return BoardOut(
        columns=[
            BoardColumnOut(
                status=status,
                cards=[
                    BoardCardOut(
                        work_order_id=card.work_order_id,
                        number=card.number,
                        plate=format_plate(card.plate, card.plate_foreign),
                        plate_foreign=card.plate_foreign,
                        brand=card.brand,
                        model=card.model,
                        model_year=card.model_year,
                        technician_name=card.technician_name,
                        promised_at=card.promised_at,
                        late=card.late,
                        **vars(extras[card.work_order_id]),
                    )
                    for card in cards
                ],
            )
            for status, cards in columns.items()
        ]
    )


@router.get("/technicians")
def technicians(session: DbSession, actor: CurrentActor) -> list[TechnicianOut]:
    return [
        TechnicianOut(id=staff.id, full_name=staff.full_name)
        for staff in workorders.technicians(session, actor)
    ]


@router.get("/work-orders/{work_order_id}")
def work_order(
    work_order_id: RecordId, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> WorkOrderOut:
    return work_order_detail(session, clock, actor, work_order_id)


@router.post("/work-orders/{work_order_id}/assign")
def assign(
    work_order_id: RecordId,
    body: AssignIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> WorkOrderOut:
    workorders.assign(
        session,
        clock,
        actor,
        work_order_id,
        body.technician_id,
        body.promised_at,
        body.needs_diagnosis,
    )
    return work_order_detail(session, clock, actor, work_order_id)


@router.put("/work-orders/{work_order_id}/schedule")
def schedule(
    work_order_id: RecordId,
    body: ScheduleIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> WorkOrderOut:
    workorders.reschedule(
        session, clock, actor, work_order_id, body.technician_id, body.promised_at
    )
    return work_order_detail(session, clock, actor, work_order_id)


@router.post("/work-orders/{work_order_id}/transitions")
def change_status(
    work_order_id: RecordId,
    body: TransitionIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> WorkOrderOut:
    workorders.change_status(
        session, clock, actor, work_order_id, body.to_status, body.reason
    )
    return work_order_detail(session, clock, actor, work_order_id)


@router.post("/work-orders/{work_order_id}/lines", status_code=201)
def add_line(
    work_order_id: RecordId,
    body: LineIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> WorkOrderOut:
    workorders.add_line(session, clock, actor, work_order_id, body.to_input())
    return work_order_detail(session, clock, actor, work_order_id)


@router.put("/lines/{line_id}")
def update_line(
    line_id: RecordId,
    body: LineIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> WorkOrderOut:
    line = workorders.update_line(session, actor, line_id, body.to_input())
    return work_order_detail(session, clock, actor, line.work_order_id)


@router.delete("/lines/{line_id}")
def delete_line(
    line_id: RecordId, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> WorkOrderOut:
    work_order_id = workorders.delete_line(session, actor, line_id)
    return work_order_detail(session, clock, actor, work_order_id)
