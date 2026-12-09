"""Teslim ve kapanış yolları (UC-07; FR-14, FR-19, FR-32).

Masa yoludur (`require_desk`). Kapanış isteği yazma kilidini istek başında
alır (`deps.db_session`); kontrol, imza temizliği ve yazma aynı işlemdedir.
İmza base64 kodlu PNG'dir; çözülmeyen imza servisin imza hatasını alır.
"""

import binascii
from base64 import b64decode
from datetime import date, datetime

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field, StrictBool, StrictInt

from servisflow.api.approvals import SIGNATURE_LIMIT
from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    require_desk,
)
from servisflow.api.workorders import TEXT_LIMIT, AmountsOut, LineOut, line_out
from servisflow.services import delivery
from servisflow.services.errors import ValidationError
from servisflow.services.money import Amounts
from servisflow.services.photos import SIGNATURE_INVALID
from servisflow.services.vehicles import format_plate
from servisflow.services.workflow import Status

router = APIRouter(
    prefix="/api", tags=["delivery"], dependencies=[Depends(require_desk)]
)


class HandoverIn(BaseModel):
    """Kapanış formu. Eksik madde KT-3 hatasıyla döner; alan boş gelebilir."""

    km_out: StrictInt | None = None
    received_by_name: str = Field(default="", max_length=TEXT_LIMIT)
    declaration_accepted: StrictBool = False
    signature_png_base64: str | None = Field(default=None, max_length=SIGNATURE_LIMIT)
    next_service_km: StrictInt | None = None
    next_service_date: date | None = None


class SlipOut(BaseModel):
    """Kayıtlı servis fişi; toplamlar kapanış anının kopyası (BR-14)."""

    id: int
    km_out: int
    received_by_name: str
    delivered_at: datetime
    delivered_by_name: str
    totals: AmountsOut
    next_service_km: int | None
    next_service_date: date | None


class DeliveryOut(BaseModel):
    """Kapanış ekranı (S6): kontrol bilgisi ve fiş (önizleme ya da kayıtlı)."""

    work_order_id: int
    number: str
    status: Status
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    owner_name: str
    km_in: int
    proposed_count: int
    approved: list[LineOut]
    deferred: list[LineOut]
    totals: AmountsOut
    slip: SlipOut | None


def _amounts(amounts: Amounts) -> AmountsOut:
    return AmountsOut(
        net_kurus=amounts.net_kurus,
        vat_kurus=amounts.vat_kurus,
        total_kurus=amounts.total_kurus,
    )


def _signature(encoded: str | None) -> bytes | None:
    if encoded is None:
        return None
    try:
        return b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValidationError(SIGNATURE_INVALID) from exc


def _slip(slip: delivery.Slip | None) -> SlipOut | None:
    if slip is None:
        return None
    return SlipOut(**(vars(slip) | {"totals": _amounts(slip.totals)}))


def _out(view: delivery.DeliveryView) -> DeliveryOut:
    work_order, vehicle = view.work_order, view.vehicle
    return DeliveryOut(
        work_order_id=work_order.id,
        number=work_order.number,
        status=Status(work_order.status),
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        brand=vehicle.brand,
        model=vehicle.model,
        model_year=vehicle.model_year,
        owner_name=view.owner_name,
        km_in=view.km_in,
        proposed_count=view.proposed_count,
        approved=[line_out(line) for line in view.approved],
        deferred=[line_out(line) for line in view.deferred],
        totals=_amounts(view.totals),
        slip=_slip(view.slip),
    )


@router.get("/work-orders/{work_order_id}/delivery")
def delivery_view(
    work_order_id: RecordId, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> DeliveryOut:
    return _out(delivery.delivery_view(session, clock, actor, work_order_id))


@router.post("/work-orders/{work_order_id}/close")
def close(
    work_order_id: RecordId,
    body: HandoverIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> DeliveryOut:
    delivery.close_work_order(
        session,
        clock,
        actor,
        work_order_id,
        delivery.Handover(
            km_out=body.km_out,
            received_by_name=body.received_by_name,
            declaration_accepted=body.declaration_accepted,
            signature=_signature(body.signature_png_base64),
            next_service_km=body.next_service_km,
            next_service_date=body.next_service_date,
        ),
    )
    session.flush()
    return _out(delivery.delivery_view(session, clock, actor, work_order_id))


@router.get(
    "/work-orders/{work_order_id}/slip/signature",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
def slip_signature(
    work_order_id: RecordId, session: DbSession, actor: CurrentActor
) -> Response:
    return Response(
        content=delivery.slip_signature(session, actor, work_order_id),
        media_type="image/png",
        headers={"Cache-Control": "private, no-store"},
    )
