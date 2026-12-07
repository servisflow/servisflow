"""Servis bilgileri ve varsayılanlar (FR-02, BR-02, BR-03)."""

from decimal import Decimal

import pytest
from factories import make_staff
from sqlalchemy import func, select

from servisflow.repository.models import ShopSettings
from servisflow.services import shop
from servisflow.services.access import Actor, Role
from servisflow.services.errors import PermissionDeniedError, ValidationError

pytestmark = pytest.mark.req("FR-02")

VALID = {
    "name": "Deneme Oto Servis",
    "phone": "0212 555 00 00",
    "address": "Deneme Mah. Örnek Sok. No: 1",
    "hourly_rate_try": Decimal("1500"),
    "default_vat_rate": 20,
}


@pytest.fixture
def actor(session):
    return Actor(staff_id=make_staff(session, Role.MANAGER).id, role=Role.MANAGER)


def save(session, actor, **overrides):
    return shop.update_settings(session, actor, **{**VALID, **overrides})


def test_kurulumdan_sonra_ayar_yoktur(session, actor):
    assert shop.get_settings(session, actor) is None


def test_ilk_kayit_ayari_acar_ikincisi_ayni_satiri_degistirir(session, actor):
    save(session, actor)
    save(session, actor, name="Yeni Ad", hourly_rate_try=Decimal("1750"))
    settings = shop.get_settings(session, actor)
    assert settings.name == "Yeni Ad"
    assert settings.phone == "2125550000"
    assert settings.hourly_rate_kurus == 175_000
    assert settings.default_vat_rate == 20
    assert session.scalar(select(func.count()).select_from(ShopSettings)) == 1


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "rate, kurus", [(Decimal("1"), 100), (Decimal("1000000"), 100_000_000)]
)
def test_saat_ucreti_sinirda_kabul_edilir(session, actor, rate, kurus):
    assert save(session, actor, hourly_rate_try=rate).hourly_rate_kurus == kurus


@pytest.mark.req("BR-03")
@pytest.mark.parametrize("vat", [0, 1, 10, 20])
def test_kdv_orani_kabul_edilir(session, actor, vat):
    assert save(session, actor, default_vat_rate=vat).default_vat_rate == vat


@pytest.mark.parametrize(
    "raw, stored",
    [
        ("0212 555 00 00", "2125550000"),
        ("(0532) 123-45-67", "5321234567"),
        ("5321234567", "5321234567"),
        ("0850 222 00 00", "8502220000"),
    ],
)
def test_telefon_temizlenir(session, actor, raw, stored):
    assert save(session, actor, phone=raw).phone == stored


INVALID = [
    pytest.param(
        {"hourly_rate_try": Decimal("0")}, id="ucret-0", marks=pytest.mark.req("BR-02")
    ),
    pytest.param(
        {"hourly_rate_try": Decimal("1000001")},
        id="ucret-ust",
        marks=pytest.mark.req("BR-02"),
    ),
    pytest.param(
        {"hourly_rate_try": Decimal("1500.50")},
        id="ucret-kurus",
        marks=pytest.mark.req("BR-02"),
    ),
    pytest.param({"default_vat_rate": 18}, id="kdv-18", marks=pytest.mark.req("BR-03")),
    pytest.param({"name": " "}, id="ad-bos"),
    pytest.param({"name": "x" * 101}, id="ad-uzun"),
    pytest.param({"address": ""}, id="adres-bos"),
    pytest.param({"address": "x" * 201}, id="adres-uzun"),
    pytest.param({"phone": "0212 555 00 0"}, id="telefon-9-hane"),
    pytest.param({"phone": "0212 555 00 000"}, id="telefon-11-hane"),
    pytest.param({"phone": "00212 555 00 00"}, id="telefon-00"),
    pytest.param({"phone": "0212 ABC 00 00"}, id="telefon-harf"),
    pytest.param({"phone": "+90 212 555 00 00"}, id="telefon-arti"),
]


@pytest.mark.parametrize("overrides", INVALID)
def test_gecersiz_ayar_reddedilir_ve_kayit_degismez(session, actor, overrides):
    save(session, actor)
    with pytest.raises(ValidationError):
        save(session, actor, **overrides)
    assert shop.get_settings(session, actor).name == VALID["name"]


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize("role", [Role.ADVISOR, Role.TECHNICIAN])
def test_yalniz_yonetici_ayarlari_acar_ve_degistirir(session, role):
    other = Actor(staff_id=make_staff(session, role).id, role=role)
    with pytest.raises(PermissionDeniedError):
        shop.get_settings(session, other)
    with pytest.raises(PermissionDeniedError):
        save(session, other)
