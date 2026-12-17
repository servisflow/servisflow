"""Personel yönetimi yolları (UC-01; FR-02). Yetkiyi servis denetler (ADR-009)."""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, Field

from servisflow.api.deps import ClockDep, CurrentActor, DbSession, RecordId
from servisflow.services import staff as staff_service
from servisflow.services.access import Role
from servisflow.services.auth import FULL_NAME_MAX, PASSWORD_MAX, USERNAME_MAX

router = APIRouter(prefix="/api/staff", tags=["staff"])


class StaffOut(BaseModel):
    id: int
    full_name: str
    username: str
    role: Role
    active: bool
    must_change_password: bool
    specialty: str | None
    last_login_at: datetime | None


class StaffIn(BaseModel):
    full_name: str = Field(max_length=FULL_NAME_MAX)
    username: str = Field(max_length=USERNAME_MAX)
    role: Role
    temp_password: str = Field(max_length=PASSWORD_MAX)
    specialty: str | None = Field(default=None, max_length=staff_service.SPECIALTY_MAX)


class RoleIn(BaseModel):
    role: Role
    # null: teknisyenin uzmanlığı kalır; boş metin siler (FR-02).
    specialty: str | None = Field(default=None, max_length=staff_service.SPECIALTY_MAX)


def _out(staff) -> StaffOut:
    return StaffOut(
        id=staff.id,
        full_name=staff.full_name,
        username=staff.username,
        role=Role(staff.role),
        active=staff.active,
        must_change_password=staff.must_change_password,
        specialty=staff.specialty,
        last_login_at=staff.last_login_at,
    )


@router.get("")
def list_staff(actor: CurrentActor, session: DbSession) -> list[StaffOut]:
    return [_out(s) for s in staff_service.list_staff(session, actor)]


@router.post("", status_code=201)
def add_staff(body: StaffIn, actor: CurrentActor, session: DbSession) -> StaffOut:
    staff = staff_service.add_staff(
        session,
        actor,
        body.full_name,
        body.username,
        body.role,
        body.temp_password,
        body.specialty,
    )
    return _out(staff)


@router.patch("/{staff_id}")
def change_role(
    staff_id: RecordId, body: RoleIn, actor: CurrentActor, session: DbSession
) -> StaffOut:
    return _out(
        staff_service.change_role(session, actor, staff_id, body.role, body.specialty)
    )


@router.post("/{staff_id}/deactivate")
def deactivate(
    staff_id: RecordId, actor: CurrentActor, session: DbSession, clock: ClockDep
) -> StaffOut:
    return _out(staff_service.deactivate(session, clock, actor, staff_id))


@router.post("/{staff_id}/activate")
def activate(staff_id: RecordId, actor: CurrentActor, session: DbSession) -> StaffOut:
    """Pasif personeli yeniden etkinleştirir (BR-16)."""
    return _out(staff_service.activate(session, actor, staff_id))
