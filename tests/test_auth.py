"""Giriş, CAPTCHA, parola değişimi ve ilk yönetici (FR-01, FR-02, ADR-006)."""

import re
from datetime import timedelta

import pytest
from argon2 import PasswordHasher
from sqlalchemy import func, select

from servisflow.repository.models import CaptchaChallenge, LoginAttempt, Staff
from servisflow.services import auth
from servisflow.services.errors import (
    AuthenticationError,
    ConflictError,
    ValidationError,
)
from servisflow.services.sessions import resolve_staff, start_session

pytestmark = pytest.mark.req("FR-01")

PAROLA = "dogru-parola-123"


@pytest.fixture
def manager(session):
    return auth.create_first_manager(session, "Deneme Yönetici", "yonetici", PAROLA)


def fail(session, clock, username="yonetici", password="yanlis", captcha=None):
    with pytest.raises(AuthenticationError) as info:
        auth.authenticate(session, clock, username, password, captcha)
    clock.advance(timedelta(minutes=1))
    return str(info.value)


def attempts(session):
    return session.scalar(select(func.count()).select_from(LoginAttempt))


def answer_of(question):
    """Soruyu bir insan gibi çözer: "3 + 5 kaç eder?" -> "8"."""
    left, right = re.fullmatch(r"(\d+) \+ (\d+) kaç eder\?", question).groups()
    return str(int(left) + int(right))


def solved(question):
    return auth.CaptchaReply(question.token, answer_of(question.question))


def lock(session, clock, username="yonetici"):
    """3 hatalı deneme: bu ad için CAPTCHA gerekir."""
    for _ in range(3):
        fail(session, clock, username=username)


def test_ilk_yonetici_argon2id_ozetle_acilir(session, manager):
    row = session.get(Staff, manager.id)
    assert row.role == "manager" and row.active
    assert row.password_hash.startswith("$argon2id$")
    assert PAROLA not in row.password_hash


@pytest.mark.req("FR-02")
def test_personel_varken_ilk_yonetici_acilmaz(session, manager):
    with pytest.raises(ConflictError):
        auth.create_first_manager(session, "İkinci", "ikinci", PAROLA)


@pytest.mark.req("FR-02")
@pytest.mark.parametrize(
    "full_name, username, password",
    [
        ("", "yonetici", PAROLA),
        ("x" * 101, "yonetici", PAROLA),
        ("Ad", "ab", PAROLA),
        ("Ad", "x" * 51, PAROLA),
        ("Ad", "yonetici", "kisa123"),
        ("Ad", "yonetici", "x" * 129),
        ("A\x00d", "yonetici", PAROLA),
        ("Ad", "yone\x00tici", PAROLA),
        ("Ad", "ab\x00cd", PAROLA),
        ("Ad", "yone\x1btici", PAROLA),
    ],
)
def test_gecersiz_ilk_yonetici_bilgisi(session, full_name, username, password):
    with pytest.raises(ValidationError):
        auth.create_first_manager(session, full_name, username, password)


@pytest.mark.req("FR-02")
@pytest.mark.parametrize(
    "full_name, username, password",
    [("x", "abc", "x" * 8), ("x" * 100, "x" * 50, "x" * 128)],
)
def test_sinirdaki_ilk_yonetici_bilgisi(session, full_name, username, password):
    auth.create_first_manager(session, full_name, username, password)


def test_dogru_parolayla_giris(session, clock, manager):
    staff = auth.authenticate(session, clock, " yonetici ", PAROLA)
    assert staff.id == manager.id
    assert staff.last_login_at == clock.now()


def test_yanlis_parola_ve_olmayan_kullanici_ayni_mesaji_alir(session, clock, manager):
    assert fail(session, clock) == fail(session, clock, username="olmayan")


def test_pasif_personel_dogru_parolayla_giremez(session, clock, manager):
    manager.active = False
    session.flush()
    message = fail(session, clock, password=PAROLA)
    assert message == fail(session, clock)


def test_her_deneme_kaydedilir(session, clock, manager):
    fail(session, clock)
    auth.authenticate(session, clock, "yonetici", PAROLA)
    assert attempts(session) == 2


def test_uc_hatadan_sonra_captcha_istenir(session, clock, manager):
    for _ in range(2):
        fail(session, clock)
    assert auth.captcha_for(session, clock, "yonetici") is None
    fail(session, clock)
    question = auth.captcha_for(session, clock, "yonetici")
    assert question is not None
    fail(session, clock, password=PAROLA)
    auth.authenticate(session, clock, "yonetici", PAROLA, solved(question))
    assert not auth.captcha_required(session, "yonetici")


@pytest.mark.parametrize("username", ["yonetici", "olmayan"])
def test_var_olan_ve_olmayan_ad_ayni_captcha_davranisini_gorur(
    session, clock, manager, username
):
    for _ in range(2):
        fail(session, clock, username=username)
    assert auth.captcha_for(session, clock, username) is None
    fail(session, clock, username=username)
    assert auth.captcha_for(session, clock, username) is not None


def test_yanlis_captcha_yanitiyla_dogru_parola_reddedilir(session, clock, manager):
    lock(session, clock)
    question = auth.captcha_for(session, clock, "yonetici")
    wrong = str(int(answer_of(question.question)) + 1)
    fail(
        session,
        clock,
        password=PAROLA,
        captcha=auth.CaptchaReply(question.token, wrong),
    )


def test_captcha_sorusu_tek_kullanimliktir(session, clock, manager):
    lock(session, clock)
    reply = solved(auth.captcha_for(session, clock, "yonetici"))
    fail(session, clock, captcha=reply)
    fail(session, clock, password=PAROLA, captcha=reply)


@pytest.mark.parametrize(
    "wait, accepted",
    [
        (timedelta(minutes=10) - timedelta(seconds=1), True),
        (timedelta(minutes=10), False),
    ],
)
def test_captcha_sorusu_10_dakika_gecerlidir(session, clock, manager, wait, accepted):
    lock(session, clock)
    reply = solved(auth.captcha_for(session, clock, "yonetici"))
    clock.advance(wait)
    if accepted:
        auth.authenticate(session, clock, "yonetici", PAROLA, reply)
    else:
        fail(session, clock, password=PAROLA, captcha=reply)


@pytest.mark.parametrize(
    "reply",
    [None, auth.CaptchaReply("", "8"), auth.CaptchaReply("olmayan-anahtar", "8")],
)
def test_captchasiz_ya_da_bilinmeyen_soruyla_giris_reddedilir(
    session, clock, manager, reply
):
    lock(session, clock)
    fail(session, clock, password=PAROLA, captcha=reply)


def test_suresi_gecen_sorular_yeni_soru_uretilince_silinir(session, clock):
    auth.new_captcha(session, clock)
    clock.advance(timedelta(minutes=10))
    auth.new_captcha(session, clock)
    count = session.scalar(select(func.count()).select_from(CaptchaChallenge))
    assert count == 1


def test_olmayan_ad_da_ayni_sayilir(session, clock):
    for _ in range(3):
        fail(session, clock, username="olmayan")
    assert auth.captcha_required(session, "olmayan")


def test_zayif_ozet_giriste_yenilenir(session, clock, manager):
    manager.password_hash = PasswordHasher(time_cost=1, memory_cost=1024).hash(PAROLA)
    session.flush()
    weak = manager.password_hash
    auth.authenticate(session, clock, "yonetici", PAROLA)
    assert manager.password_hash != weak
    assert auth.authenticate(session, clock, "yonetici", PAROLA)


YENI = "yeni-parola-456"


@pytest.mark.req("FR-02")
def test_parola_degisince_yeni_parola_gecer_eskisi_gecmez(session, clock, manager):
    auth.change_password(session, clock, manager.id, PAROLA, YENI)
    auth.authenticate(session, clock, "yonetici", YENI)
    fail(session, clock, password=PAROLA)


@pytest.mark.req("FR-02")
def test_parola_degisince_oturumlar_biter_ve_bayrak_kalkar(session, clock, manager):
    manager.must_change_password = True
    token, _ = start_session(session, clock, manager)
    staff = auth.change_password(session, clock, manager.id, PAROLA, YENI)
    assert staff.must_change_password is False
    with pytest.raises(AuthenticationError):
        resolve_staff(session, clock, token)


@pytest.mark.req("FR-02")
@pytest.mark.parametrize(
    "current, new",
    [
        ("yanlis-parola", YENI),
        (PAROLA, PAROLA),
        (PAROLA, "kisa123"),
        (PAROLA, "x" * 129),
    ],
)
def test_gecersiz_parola_degisimi_reddedilir(session, clock, manager, current, new):
    with pytest.raises(ValidationError):
        auth.change_password(session, clock, manager.id, current, new)
    auth.authenticate(session, clock, "yonetici", PAROLA)
