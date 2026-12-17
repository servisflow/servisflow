"""Giriş, CAPTCHA, parola değişimi, çıkış ve oturumdaki personel.

UC-01; FR-01, FR-02, ADR-006, ADR-016.
"""

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from servisflow.api.deps import (
    CSRF_COOKIE,
    SESSION_COOKIE,
    ClockDep,
    CurrentStaff,
    DbSession,
    current_staff,
)
from servisflow.services import shop
from servisflow.services.access import Role, permissions_for
from servisflow.services.auth import (
    CAPTCHA_ANSWER_MAX,
    PASSWORD_MAX,
    USERNAME_MAX,
    CaptchaReply,
    authenticate,
    captcha_for,
    change_password,
)
from servisflow.services.errors import AuthenticationError
from servisflow.services.sessions import SESSION_TTL, end_session, start_session

router = APIRouter(prefix="/api/auth", tags=["auth"])
COOKIE_MAX_AGE = int(SESSION_TTL.total_seconds())


TOKEN_MAX = 64


class LoginIn(BaseModel):
    username: str = Field(max_length=USERNAME_MAX)
    password: str = Field(max_length=PASSWORD_MAX)
    captcha_token: str | None = Field(default=None, max_length=TOKEN_MAX)
    captcha_answer: str | None = Field(default=None, max_length=CAPTCHA_ANSWER_MAX)


class CaptchaIn(BaseModel):
    username: str = Field(max_length=USERNAME_MAX)


class CaptchaOut(BaseModel):
    """CAPTCHA gerekmiyorsa `required` false, soru alanları boştur."""

    required: bool
    token: str | None = None
    question: str | None = None


class PasswordIn(BaseModel):
    current_password: str = Field(max_length=PASSWORD_MAX)
    new_password: str = Field(max_length=PASSWORD_MAX)


class MeOut(BaseModel):
    """Oturumdaki personel; `shop_name` ayarlar kaydedilmediyse boştur."""

    id: int
    full_name: str
    username: str
    role: Role
    must_change_password: bool
    permissions: list[str]
    shop_name: str | None


def _me(session, staff) -> MeOut:
    role = Role(staff.role)
    return MeOut(
        id=staff.id,
        full_name=staff.full_name,
        username=staff.username,
        role=role,
        must_change_password=staff.must_change_password,
        permissions=[action.value for action in permissions_for(role)],
        shop_name=shop.shop_name(session),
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


def _open_session(session, clock, staff, response: Response) -> None:
    token, csrf = start_session(session, clock, staff)
    response.set_cookie(
        value=token, max_age=COOKIE_MAX_AGE, **_cookie_args(SESSION_COOKIE)
    )
    response.set_cookie(value=csrf, max_age=COOKIE_MAX_AGE, **_cookie_args(CSRF_COOKIE))


@router.post("/login")
def login(
    body: LoginIn, response: Response, session: DbSession, clock: ClockDep
) -> MeOut:
    reply = None
    if body.captcha_token is not None:
        reply = CaptchaReply(body.captcha_token, body.captcha_answer or "")
    try:
        staff = authenticate(session, clock, body.username, body.password, reply)
    except AuthenticationError:
        # Deneme kaydı ve kullanılan soru geri alınmasın; CAPTCHA sayacı
        # denemelere dayanır ve soru tek kullanımlıktır (FR-01).
        session.commit()
        raise
    _open_session(session, clock, staff, response)
    return _me(session, staff)


@router.post("/captcha")
def captcha(body: CaptchaIn, session: DbSession, clock: ClockDep) -> CaptchaOut:
    """Bu ad için CAPTCHA gerekiyorsa yeni soru verir (FR-01)."""
    question = captcha_for(session, clock, body.username)
    if question is None:
        return CaptchaOut(required=False)
    return CaptchaOut(required=True, token=question.token, question=question.question)


@router.post("/password")
def password(
    body: PasswordIn,
    response: Response,
    staff: CurrentStaff,
    session: DbSession,
    clock: ClockDep,
) -> MeOut:
    """Parolayı değiştirir; bütün oturumlar biter, bu tarayıcıya yenisi açılır."""
    changed = change_password(
        session, clock, staff.id, body.current_password, body.new_password
    )
    _open_session(session, clock, changed, response)
    return _me(session, changed)


@router.post(
    "/logout",
    status_code=204,
    response_class=Response,
    dependencies=[Depends(current_staff)],
)
def logout(request: Request, session: DbSession, clock: ClockDep) -> Response:
    end_session(session, clock, request.cookies.get(SESSION_COOKIE))
    response = Response(status_code=204)
    for name in (SESSION_COOKIE, CSRF_COOKIE):
        response.delete_cookie(**_cookie_args(name))
    return response


@router.get("/me")
def me(staff: CurrentStaff, session: DbSession) -> MeOut:
    return _me(session, staff)
