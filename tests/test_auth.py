"""Giriş ve ilk yönetici (FR-01, FR-02, ADR-006)."""

from datetime import timedelta

import pytest
from argon2 import PasswordHasher
from sqlalchemy import func, select

from servisflow.repository.models import LoginAttempt, Staff
from servisflow.services import auth
from servisflow.services.errors import (
    AuthenticationError,
    ConflictError,
    ValidationError,
)

pytestmark = pytest.mark.req("FR-01")

PAROLA = "dogru-parola-123"


@pytest.fixture
def manager(session):
    return auth.create_first_manager(session, "Deneme Yönetici", "yonetici", PAROLA)


def fail(session, clock, username="yonetici", password="yanlis", captcha=False):
    with pytest.raises(AuthenticationError) as info:
        auth.authenticate(session, clock, username, password, captcha)
    clock.advance(timedelta(minutes=1))
    return str(info.value)


def attempts(session):
    return session.scalar(select(func.count()).select_from(LoginAttempt))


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
    staff = auth.authenticate(session, clock, " yonetici ", PAROLA, False)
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
    auth.authenticate(session, clock, "yonetici", PAROLA, False)
    assert attempts(session) == 2


def test_uc_hatadan_sonra_captcha_istenir(session, clock, manager):
    for _ in range(2):
        fail(session, clock)
    assert not auth.captcha_required(session, "yonetici")
    fail(session, clock)
    assert auth.captcha_required(session, "yonetici")
    fail(session, clock, password=PAROLA)
    auth.authenticate(session, clock, "yonetici", PAROLA, True)
    assert not auth.captcha_required(session, "yonetici")


def test_olmayan_ad_da_ayni_sayilir(session, clock):
    for _ in range(3):
        fail(session, clock, username="olmayan")
    assert auth.captcha_required(session, "olmayan")


def test_zayif_ozet_giriste_yenilenir(session, clock, manager):
    manager.password_hash = PasswordHasher(time_cost=1, memory_cost=1024).hash(PAROLA)
    session.flush()
    weak = manager.password_hash
    auth.authenticate(session, clock, "yonetici", PAROLA, False)
    assert manager.password_hash != weak
    assert auth.authenticate(session, clock, "yonetici", PAROLA, False)
