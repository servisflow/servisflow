"""Personel yönetimi (FR-02, BR-16, ADR-009, ADR-016)."""

import pytest
from factories import make_staff
from sqlalchemy import select

from servisflow.repository.models import Staff, StaffSession
from servisflow.services import auth, staff
from servisflow.services.access import Actor, Role
from servisflow.services.errors import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.sessions import resolve_actor, resolve_staff, start_session

pytestmark = pytest.mark.req("FR-02")

GECICI = "gecici-parola-1"


@pytest.fixture
def manager(session):
    return make_staff(session, Role.MANAGER)


@pytest.fixture
def actor(manager):
    return Actor(staff_id=manager.id, role=Role.MANAGER)


def add(session, actor, username="danisman", role=Role.ADVISOR):
    return staff.add_staff(session, actor, "Deneme Danışman", username, role, GECICI)


def test_eklenen_personel_gecici_parolayla_girer_ve_parola_degistirmeli(
    session, clock, actor
):
    added = add(session, actor)
    signed_in = auth.authenticate(session, clock, "danisman", GECICI)
    assert signed_in.id == added.id and signed_in.must_change_password
    assert GECICI not in session.get(Staff, added.id).password_hash
    token, _ = start_session(session, clock, signed_in)
    with pytest.raises(PermissionDeniedError):
        resolve_actor(session, clock, token)
    auth.change_password(session, clock, added.id, GECICI, "kalici-parola-1")
    token, _ = start_session(session, clock, signed_in)
    assert resolve_actor(session, clock, token).role == Role.ADVISOR


@pytest.mark.parametrize("username", ["danisman", " danisman "])
def test_ayni_kullanici_adi_ikinci_kez_eklenemez(session, actor, username):
    add(session, actor)
    with pytest.raises(ConflictError):
        add(session, actor, username=username)


@pytest.mark.parametrize(
    "full_name, username, password",
    [
        (" ", "danisman", GECICI),
        ("x" * 101, "danisman", GECICI),
        ("Ad", "ab", GECICI),
        ("Ad", "x" * 51, GECICI),
        ("Ad", "danisman", "kisa123"),
    ],
)
def test_gecersiz_personel_bilgisi(session, actor, full_name, username, password):
    with pytest.raises(ValidationError):
        staff.add_staff(session, actor, full_name, username, Role.ADVISOR, password)


def test_liste_once_aktifleri_sonra_pasifleri_verir(session, clock, actor, manager):
    passive = add(session, actor, username="pasif")
    staff.deactivate(session, clock, actor, passive.id)
    active = add(session, actor, username="aktif")
    listed = [s.id for s in staff.list_staff(session, actor)]
    assert listed.index(active.id) < listed.index(passive.id)
    assert manager.id in listed


def test_rol_degisir(session, actor):
    added = add(session, actor)
    assert staff.change_role(session, actor, added.id, Role.TECHNICIAN).role == (
        Role.TECHNICIAN
    )


def test_baska_aktif_yonetici_varken_yonetici_rolu_degisir(session, actor, manager):
    make_staff(session, Role.MANAGER)
    staff.change_role(session, actor, manager.id, Role.ADVISOR)
    assert session.get(Staff, manager.id).role == Role.ADVISOR


@pytest.mark.req("BR-16")
def test_son_aktif_yoneticinin_rolu_degismez(session, actor, manager):
    make_staff(session, Role.MANAGER, active=False)
    with pytest.raises(ConflictError):
        staff.change_role(session, actor, manager.id, Role.ADVISOR)
    assert session.get(Staff, manager.id).role == Role.MANAGER


def test_son_yonetici_yonetici_olarak_kalabilir(session, actor, manager):
    assert staff.change_role(session, actor, manager.id, Role.MANAGER).role == (
        Role.MANAGER
    )


def test_pasif_personel_giremez_ve_oturumu_biter(session, clock, actor):
    added = add(session, actor)
    token, _ = start_session(session, clock, added)
    staff.deactivate(session, clock, actor, added.id)
    with pytest.raises(AuthenticationError):
        resolve_staff(session, clock, token)
    ended = session.scalars(
        select(StaffSession.ended_at).where(StaffSession.staff_id == added.id)
    ).all()
    assert ended == [clock.now()]
    with pytest.raises(AuthenticationError):
        auth.authenticate(session, clock, "danisman", GECICI)


def test_pasiflestirme_tekrarlaninca_degisiklik_olmaz(session, clock, actor):
    added = add(session, actor)
    staff.deactivate(session, clock, actor, added.id)
    assert staff.deactivate(session, clock, actor, added.id).active is False


@pytest.mark.req("BR-16")
def test_son_aktif_yonetici_pasiflestirilemez(session, clock, actor, manager):
    make_staff(session, Role.MANAGER, active=False)
    with pytest.raises(ConflictError):
        staff.deactivate(session, clock, actor, manager.id)
    assert session.get(Staff, manager.id).active is True


@pytest.mark.req("BR-16")
def test_baska_yonetici_varken_yonetici_kendini_pasiflestirebilir(
    session, clock, actor, manager
):
    make_staff(session, Role.MANAGER)
    assert staff.deactivate(session, clock, actor, manager.id).active is False
    managers = session.scalars(
        select(Staff).where(Staff.role == Role.MANAGER, Staff.active.is_(True))
    ).all()
    assert len(managers) == 1


@pytest.mark.parametrize(
    "call",
    [
        lambda s, c, a: staff.change_role(s, a, 9999, Role.ADVISOR),
        lambda s, c, a: staff.deactivate(s, c, a, 9999),
        lambda s, c, a: staff.activate(s, a, 9999),
    ],
)
def test_olmayan_personel(session, clock, actor, call):
    with pytest.raises(NotFoundError):
        call(session, clock, actor)


CALLS = {
    "list_staff": lambda s, c, a, t: staff.list_staff(s, a),
    "add_staff": lambda s, c, a, t: add(s, a, username="yeni"),
    "change_role": lambda s, c, a, t: staff.change_role(s, a, t, Role.MANAGER),
    "deactivate": lambda s, c, a, t: staff.deactivate(s, c, a, t),
    "activate": lambda s, c, a, t: staff.activate(s, a, t),
}


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize("role", [Role.ADVISOR, Role.TECHNICIAN])
@pytest.mark.parametrize("name", CALLS)
def test_yalniz_yonetici_personel_yonetir(session, clock, role, name):
    target = make_staff(session, Role.TECHNICIAN)
    caller = make_staff(session, role)
    with pytest.raises(PermissionDeniedError):
        CALLS[name](session, clock, Actor(staff_id=caller.id, role=role), target.id)
    assert session.get(Staff, target.id).active is True


# --- Uzmanlık ve yeniden etkinleştirme (FR-02, BR-16) ------------------------


def add_technician(session, actor, specialty="Fren ve süspansiyon"):
    return staff.add_staff(
        session, actor, "Deneme Usta", "usta", Role.TECHNICIAN, GECICI, specialty
    )


def test_teknisyen_uzmanligiyla_eklenir_bos_uzmanlik_saklanmaz(session, actor):
    assert add_technician(session, actor).specialty == "Fren ve süspansiyon"
    other = staff.add_staff(
        session, actor, "Deneme Usta 2", "usta2", Role.TECHNICIAN, GECICI, "  "
    )
    assert other.specialty is None


@pytest.mark.parametrize(
    "role, specialty",
    [(Role.ADVISOR, "Fren"), (Role.MANAGER, "Fren"), (Role.TECHNICIAN, "x" * 51)],
)
def test_uzmanlik_yalniz_teknisyende_ve_en_cok_50_karakter(
    session, actor, role, specialty
):
    with pytest.raises(ValidationError):
        staff.add_staff(session, actor, "Deneme", "deneme", role, GECICI, specialty)


def test_teknisyen_olmayan_rol_uzmanligi_siler(session, actor):
    added = add_technician(session, actor)
    assert staff.change_role(session, actor, added.id, Role.ADVISOR).specialty is None


def test_rol_degisiminde_uzmanlik_verilir_verilmezse_kalir(session, actor):
    added = add_technician(session, actor)
    kept = staff.change_role(session, actor, added.id, Role.TECHNICIAN)
    assert kept.specialty == "Fren ve süspansiyon"
    changed = staff.change_role(
        session, actor, added.id, Role.TECHNICIAN, "Motor ve elektrik"
    )
    assert changed.specialty == "Motor ve elektrik"
    assert (
        staff.change_role(session, actor, added.id, Role.TECHNICIAN, "").specialty
        is None
    )


def test_danismana_rol_degisiminde_uzmanlik_verilemez(session, actor):
    added = add(session, actor)
    with pytest.raises(ValidationError):
        staff.change_role(session, actor, added.id, Role.ADVISOR, "Fren")


@pytest.mark.req("BR-16")
def test_pasif_personel_etkinlestirilir_ve_yeniden_girer(session, clock, actor):
    added = add(session, actor)
    staff.deactivate(session, clock, actor, added.id)
    assert staff.activate(session, actor, added.id).active is True
    assert staff.activate(session, actor, added.id).active is True
    assert auth.authenticate(session, clock, "danisman", GECICI).id == added.id


def test_son_giris_zamani_girisle_yazilir(session, clock, actor):
    added = add(session, actor)
    assert added.last_login_at is None
    auth.authenticate(session, clock, "danisman", GECICI)
    assert session.get(Staff, added.id).last_login_at == clock.now()
