"""Fiyatsız atölye panosu (FR-08, FR-24): TV modu ve teknisyenin salt okunur
panosu. Bütün personele açıktır; yanıtta tutar, ödeme ve müşteri yoktur.
"""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from servisflow.api.deps import ClockDep, CurrentActor, DbSession
from servisflow.services import workorders
from servisflow.services.vehicles import format_plate
from servisflow.services.workflow import Status

router = APIRouter(prefix="/api", tags=["work-orders"])


class WorkshopCardOut(BaseModel):
    """Fiyatsız pano kartı (TV modu, teknisyen): tutar, ödeme ve müşteri yok."""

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
    mine: bool  # teknisyenin kendi işi: kart işe açılır


class WorkshopColumnOut(BaseModel):
    status: Status
    cards: list[WorkshopCardOut]


class WorkshopBoardOut(BaseModel):
    columns: list[WorkshopColumnOut]


@router.get("/workshop-board")
def workshop_board(
    session: DbSession, clock: ClockDep, actor: CurrentActor
) -> WorkshopBoardOut:
    columns = workorders.workshop_board(session, clock, actor)
    return WorkshopBoardOut(
        columns=[
            WorkshopColumnOut(
                status=status,
                cards=[
                    WorkshopCardOut(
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
                        mine=card.technician_id == actor.staff_id,
                    )
                    for card in cards
                ],
            )
            for status, cards in columns.items()
        ]
    )
