"""Teknisyenin işleri, bulgu ve fiyatsız kalem önerisi yolları (UC-05; FR-09, FR-10).

Bu yolların yanıt şemalarında fiyat, tutar ve KDV alanı yoktur: teknisyen
fiyat görmez. Öneri gövdesi bilinmeyen alanı (ör. `unit_price_try`) reddeder:
teknisyen fiyat göndermez. Bulgu `multipart/form-data` ile gelir: `color`,
`note` ve birden çok `photos`. Dosyalar burada okunmaz; servis yetki, durum
ve sayı denetiminden sonra okur. Durumu değiştiren her yol işin güncel
görünümünü döner.
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from servisflow.api.deps import ClockDep, CurrentActor, DbSession, RecordId
from servisflow.api.workorders import (
    TEXT_LIMIT,
    FindingOut,
    HistoryOut,
    TransitionIn,
    finding_out,
)
from servisflow.services import findings, sync, workorders
from servisflow.services.sync import SyncKind, SyncReason, SyncResult
from servisflow.services.vehicles import format_plate
from servisflow.services.workorders import (
    ApprovalStatus,
    LineKind,
    ProposalInput,
    Status,
)

router = APIRouter(prefix="/api", tags=["jobs"])

# Servisteki 500 karakter sınırının iki katı; sınırı biraz aşan not servisin
# alan hatasını alır.
NOTE_LIMIT = 1000
COLOR_LIMIT = 20


class JobCardOut(BaseModel):
    work_order_id: int
    number: str
    status: Status
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    promised_at: datetime | None
    late: bool


class JobLineOut(BaseModel):
    """Fiyatsız kalem: teknisyen yapılacak işi ve onay durumunu görür."""

    id: int
    finding_id: int | None
    kind: LineKind
    description: str
    quantity_x100: int
    unit: str
    approval_status: ApprovalStatus
    done: bool


class JobOut(BaseModel):
    id: int
    number: str
    status: Status
    promised_at: datetime | None
    late: bool
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    advisor_name: str
    findings: list[FindingOut]
    lines: list[JobLineOut]
    history: list[HistoryOut]
    transitions: list[Status]
    findings_open: bool
    assignment_id: int
    timer_running_since: datetime | None
    timer_seconds: int


class ProposalIn(BaseModel):
    """Bulguya bağlı kalem önerisi; fiyat alanı yoktur ve gönderilemez."""

    model_config = ConfigDict(extra="forbid")

    kind: LineKind
    description: str = Field(max_length=TEXT_LIMIT)
    quantity: Decimal | None = None
    unit: str | None = Field(default=None, max_length=TEXT_LIMIT)


def _job(session, clock, actor, work_order_id: int) -> JobOut:
    session.flush()
    view = workorders.job_view(session, clock, actor, work_order_id)
    work_order, vehicle = view.work_order, view.vehicle
    return JobOut(
        id=work_order.id,
        number=work_order.number,
        status=Status(work_order.status),
        promised_at=work_order.promised_at,
        late=view.late,
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        brand=vehicle.brand,
        model=vehicle.model,
        model_year=vehicle.model_year,
        advisor_name=view.advisor_name,
        findings=[finding_out(finding) for finding in view.findings],
        lines=[
            JobLineOut(
                id=line.id,
                finding_id=line.finding_id,
                kind=LineKind(line.kind),
                description=line.description,
                quantity_x100=line.quantity_x100,
                unit=line.unit,
                approval_status=ApprovalStatus(line.approval_status),
                done=line.done_at is not None,
            )
            for line in view.lines
        ],
        history=[HistoryOut(**vars(entry)) for entry in view.history],
        transitions=view.transitions,
        findings_open=view.findings_open,
        assignment_id=work_order.assignment_id,
        timer_running_since=view.timer.running_since,
        timer_seconds=view.timer.seconds,
    )


@router.get("/my-jobs")
def my_jobs(
    session: DbSession, clock: ClockDep, actor: CurrentActor
) -> list[JobCardOut]:
    return [
        JobCardOut(
            work_order_id=card.work_order_id,
            number=card.number,
            status=card.status,
            plate=format_plate(card.plate, card.plate_foreign),
            plate_foreign=card.plate_foreign,
            brand=card.brand,
            model=card.model,
            model_year=card.model_year,
            promised_at=card.promised_at,
            late=card.late,
        )
        for card in workorders.my_jobs(session, clock, actor)
    ]


@router.get("/my-jobs/{work_order_id}")
def job(
    work_order_id: RecordId, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> JobOut:
    return _job(session, clock, actor, work_order_id)


@router.post("/my-jobs/{work_order_id}/transitions")
def change_status(
    work_order_id: RecordId,
    body: TransitionIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> JobOut:
    workorders.change_status(
        session, clock, actor, work_order_id, body.to_status, body.reason
    )
    return _job(session, clock, actor, work_order_id)


@router.post("/work-orders/{work_order_id}/findings", status_code=201)
def add_finding(
    work_order_id: RecordId,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    color: Annotated[str, Form(max_length=COLOR_LIMIT)] = "",
    note: Annotated[str | None, Form(max_length=NOTE_LIMIT)] = None,
    photos: Annotated[list[UploadFile] | None, File()] = None,
    check_item_id: Annotated[int | None, Form(ge=1)] = None,
) -> JobOut:
    findings.add_finding(
        session,
        clock,
        actor,
        work_order_id,
        color,
        note,
        [upload.file for upload in photos or []],
        check_item_id,
    )
    return _job(session, clock, actor, work_order_id)


@router.post("/findings/{finding_id}/lines", status_code=201)
def propose_line(
    finding_id: RecordId,
    body: ProposalIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> JobOut:
    line = workorders.propose_line(
        session,
        clock,
        actor,
        finding_id,
        ProposalInput(
            kind=body.kind,
            description=body.description,
            quantity=body.quantity,
            unit=body.unit,
        ),
    )
    return _job(session, clock, actor, line.work_order_id)


class SyncOutcomeOut(BaseModel):
    key: str
    result: SyncResult
    reason: SyncReason | None
    message: str | None


@router.post("/sync-items")
def apply_sync_item(
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    key: Annotated[str, Form(min_length=8, max_length=36)],
    kind: Annotated[SyncKind, Form()],
    work_order_id: Annotated[int, Form(ge=1)],
    assignment_id: Annotated[int, Form(ge=0)],
    sequence: Annotated[int, Form(ge=0)],
    client_time: Annotated[datetime, Form()],
    color: Annotated[str | None, Form(max_length=COLOR_LIMIT)] = None,
    note: Annotated[str | None, Form(max_length=NOTE_LIMIT)] = None,
    check_item_id: Annotated[int | None, Form(ge=1)] = None,
    line_id: Annotated[int | None, Form(ge=1)] = None,
    photos: Annotated[list[UploadFile] | None, File()] = None,
) -> SyncOutcomeOut:
    """Telefon kuyruğunun öğesi (UC-14, KT-5). Yanıt her zaman 200'dür;
    sonuç gövdededir: kaydedildi ya da nedeniyle reddedildi."""
    outcome = sync.apply_item(
        session,
        clock,
        actor,
        sync.SyncInput(
            key=key,
            kind=kind,
            work_order_id=work_order_id,
            assignment_id=assignment_id,
            sequence=sequence,
            client_time=client_time,
            color=color,
            note=note,
            check_item_id=check_item_id,
            photos=tuple(upload.file for upload in photos or []),
            line_id=line_id,
        ),
    )
    return SyncOutcomeOut(**vars(outcome))
