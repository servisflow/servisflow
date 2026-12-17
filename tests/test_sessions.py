"""Personel oturumu ve CSRF (ADR-016, NFR-14, R-06)."""

from datetime import timedelta

import pytest
from factories import make_staff
from sqlalchemy import select

from servisflow.repository.models import StaffSession
from servisflow.services.access import Actor, Role
from servisflow.services.errors import AuthenticationError, PermissionDeniedError
from servisflow.services.sessions import (
    end_all_sessions,
    end_session,
    resolve_actor,
    start_session,
    verify_csrf,
)

pytestmark = pytest.mark.req("NFR-14")

TWELVE_HOURS = timedelta(hours=12)  # ADR-016


@pytest.fixture
def staff(session):
    return make_staff(session, Role.ADVISOR)


@pytest.fixture
def tokens(session, clock, staff):
    return start_session(session, clock, staff)


def test_anahtarlar_256_bit_ve_veritabaninda_yalniz_ozet_var(session, tokens):
    token, csrf = tokens
    assert len(token) >= 43 and len(csrf) >= 43 and token != csrf
    row = session.scalar(select(StaffSession))
    assert len(row.token_hash) == 64
    assert token not in row.token_hash


def test_gecerli_oturum_personeli_verir(session, clock, staff, tokens):
    assert resolve_actor(session, clock, tokens[0]) == Actor(staff.id, Role.ADVISOR)


@pytest.mark.parametrize("token", [None, "", "uydurma-anahtar"])
def test_bilinmeyen_anahtar_reddedilir(session, clock, tokens, token):
    with pytest.raises(AuthenticationError):
        resolve_actor(session, clock, token)


def test_oturum_12_saat_surer(session, clock, tokens):
    clock.advance(TWELVE_HOURS - timedelta(seconds=1))
    resolve_actor(session, clock, tokens[0])
    clock.advance(timedelta(seconds=1))
    with pytest.raises(AuthenticationError):
        resolve_actor(session, clock, tokens[0])


def test_cikistan_sonra_oturum_gecersiz(session, clock, tokens):
    end_session(session, clock, tokens[0])
    with pytest.raises(AuthenticationError):
        resolve_actor(session, clock, tokens[0])


def test_cikis_iki_kez_yapilabilir_ilk_zaman_kalir(session, clock, tokens):
    end_session(session, clock, tokens[0])
    first = session.scalar(select(StaffSession.ended_at))
    clock.advance(timedelta(minutes=5))
    end_session(session, clock, tokens[0])
    end_session(session, clock, "uydurma-anahtar")
    assert session.scalar(select(StaffSession.ended_at)) == first


@pytest.mark.req("FR-02")
def test_pasif_personelin_acik_oturumu_reddedilir(session, clock, staff, tokens):
    staff.active = False
    session.flush()
    with pytest.raises(AuthenticationError):
        resolve_actor(session, clock, tokens[0])


@pytest.mark.req("NFR-04")
def test_rol_her_istekte_yeniden_okunur(session, clock, staff, tokens):
    staff.role = Role.TECHNICIAN
    session.flush()
    assert resolve_actor(session, clock, tokens[0]).role == Role.TECHNICIAN


def test_dogru_csrf_kabul_edilir(session, tokens):
    verify_csrf(session, *tokens)


@pytest.mark.parametrize(
    "header",
    [None, "", "yanlis-deger", "ğüşıöç"],
    ids=["yok", "bos", "yanlis", "ascii-disi"],
)
def test_yanlis_csrf_reddedilir(session, tokens, header):
    with pytest.raises(PermissionDeniedError):
        verify_csrf(session, tokens[0], header)


def test_baska_oturumun_csrf_degeri_gecmez(session, clock, staff, tokens):
    _, other_csrf = start_session(session, clock, staff)
    with pytest.raises(PermissionDeniedError):
        verify_csrf(session, tokens[0], other_csrf)


@pytest.mark.parametrize("token", [None, "", "bilinmeyen-anahtar"])
def test_oturumsuz_istek_401_ile_reddedilir(session, tokens, token):
    """Korunacak oturum yoksa CSRF değil oturum hatasıdır; ön yüz girişe döner."""
    with pytest.raises(AuthenticationError):
        verify_csrf(session, token, tokens[1])


@pytest.mark.req("FR-02")
def test_tum_oturumlar_yalniz_o_personel_icin_biter(session, clock, staff, tokens):
    second, _ = start_session(session, clock, staff)
    other = make_staff(session, Role.TECHNICIAN)
    other_token, _ = start_session(session, clock, other)

    end_all_sessions(session, clock, staff.id)

    for token in (tokens[0], second):
        with pytest.raises(AuthenticationError):
            resolve_actor(session, clock, token)
    assert resolve_actor(session, clock, other_token).staff_id == other.id
