"""Giriş, çıkış ve oturumdaki personel (UC-01 alt kümesi; FR-01, ADR-016)."""

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from servisflow.api.deps import (
    CSRF_COOKIE,
    SESSION_COOKIE,
    ClockDep,
    CurrentStaff,
    DbSession,
    current_actor,
)
from servisflow.services.access import Role, permissions_for
from servisflow.services.auth import PASSWORD_MAX, USERNAME_MAX, authenticate
from servisflow.services.errors import AuthenticationError
from servisflow.services.sessions import SESSION_TTL, end_session, start_session

router = APIRouter(prefix="/api/auth", tags=["auth"])
COOKIE_MAX_AGE = int(SESSION_TTL.total_seconds())


class LoginIn(BaseModel):
    username: str = Field(max_length=USERNAME_MAX)
    password: str = Field(max_length=PASSWORD_MAX)


class MeOut(BaseModel):
    id: int
    full_name: str
    username: str
    role: Role
    must_change_password: bool
    permissions: list[str]


def _me(staff) -> MeOut:
    role = Role(staff.role)
    return MeOut(
        id=staff.id,
        full_name=staff.full_name,
        username=staff.username,
        role=role,
        must_change_password=staff.must_change_password,
        permissions=[action.value for action in permissions_for(role)],
    )


def _cookie_args(name: str) -> dict:
    # CSRF çerezini ön yüz okur ve başlığa koyar; oturum çerezini okuyamaz.
    return {
        "key": name,
        "path": "/",
        "secure": True,
        "httponly": name == SESSION_COOKIE,
        "samesite": "strict",
    }


@router.post("/login")
def login(
    body: LoginIn, response: Response, session: DbSession, clock: ClockDep
) -> MeOut:
    try:
        staff = authenticate(session, clock, body.username, body.password, False)
    except AuthenticationError:
        # Deneme kaydı geri alınmasın; CAPTCHA sayacı ona dayanır (FR-01).
        session.commit()
        raise
    token, csrf = start_session(session, clock, staff)
    response.set_cookie(
        value=token, max_age=COOKIE_MAX_AGE, **_cookie_args(SESSION_COOKIE)
    )
    response.set_cookie(value=csrf, max_age=COOKIE_MAX_AGE, **_cookie_args(CSRF_COOKIE))
    return _me(staff)


@router.post(
    "/logout",
    status_code=204,
    response_class=Response,
    dependencies=[Depends(current_actor)],
)
def logout(request: Request, session: DbSession, clock: ClockDep) -> Response:
    end_session(session, clock, request.cookies.get(SESSION_COOKIE))
    response = Response(status_code=204)
    for name in (SESSION_COOKIE, CSRF_COOKIE):
        response.delete_cookie(**_cookie_args(name))
    return response


@router.get("/me")
def me(staff: CurrentStaff) -> MeOut:
    return _me(staff)
