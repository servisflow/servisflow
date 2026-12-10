"""Randevu yolları (UC-08, FR-16, BR-19).

Masa yoludur (`require_desk`). Saat dilimi verilmeyen başlangıç İstanbul
saatidir (BR-15). Yanıtlar randevunun takvim görünümüdür; hazır mesaj ve
WhatsApp bağlantısı da yanıttadır (K2).
"""

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field

from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    require_desk,
)
from servisflow.services import appointments
from servisflow.services.appointments import NOTE_MAX, AppointmentStatus

router = APIRouter(
    prefix="/api/appointments",
    tags=["appointments"],
    dependencies=[Depends(require_desk)],
)


class AppointmentIn(BaseModel):
    vehicle_id: int
    starts_at: datetime
    note: str | None = Field(default=None, max_length=NOTE_MAX + 100)


class AppointmentChangeIn(BaseModel):
    starts_at: datetime
    note: str | None = Field(default=None, max_length=NOTE_MAX + 100)


class AppointmentOut(BaseModel):
    id: int
    vehicle_id: int
    plate: str
    plate_foreign: bool
    vehicle: str
    customer_name: str
    phone_masked: str
    starts_at: datetime
    note: str | None
    status: AppointmentStatus
    late: bool
    created_by_name: str
    created_at: datetime
    work_order_id: int | None
    work_order_number: str | None
    message: str
    whatsapp_url: str


def _out(view: appointments.AppointmentView) -> AppointmentOut:
    return AppointmentOut(**vars(view))


def _view(session, clock, actor, appointment_id: int) -> AppointmentOut:
    return _out(appointments.appointment_view(session, clock, actor, appointment_id))


@router.get("")
def calendar(
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    start: date,
    days: Annotated[int, Query(ge=1, le=appointments.MAX_DAYS)] = 1,
) -> list[AppointmentOut]:
    return [
        _out(view) for view in appointments.calendar(session, clock, actor, start, days)
    ]


@router.post("", status_code=201)
def create_appointment(
    body: AppointmentIn, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> AppointmentOut:
    created = appointments.create_appointment(
        session, clock, actor, body.vehicle_id, body.starts_at, body.note
    )
    return _view(session, clock, actor, created.id)


@router.put("/{appointment_id}")
def update_appointment(
    appointment_id: RecordId,
    body: AppointmentChangeIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> AppointmentOut:
    appointments.update_appointment(
        session, clock, actor, appointment_id, body.starts_at, body.note
    )
    return _view(session, clock, actor, appointment_id)


@router.delete("/{appointment_id}", status_code=204, response_class=Response)
def delete_appointment(
    appointment_id: RecordId, session: DbSession, actor: CurrentActor
) -> Response:
    appointments.delete_appointment(session, actor, appointment_id)
    return Response(status_code=204)


@router.post("/{appointment_id}/no-show")
def mark_no_show(
    appointment_id: RecordId, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> AppointmentOut:
    appointments.mark_no_show(session, clock, actor, appointment_id)
    return _view(session, clock, actor, appointment_id)


@router.post("/{appointment_id}/arrive")
def arrive(
    appointment_id: RecordId, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> AppointmentOut:
    appointments.arrive(session, clock, actor, appointment_id)
    return _view(session, clock, actor, appointment_id)
