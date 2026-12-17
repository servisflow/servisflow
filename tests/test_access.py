"""Kayıt sahipliği ve rol izinleri (ADR-009, FR-09, NFR-04)."""

import dataclasses

import pytest

from servisflow.services.access import (
    Action,
    Actor,
    Role,
    permissions_for,
    require_assigned,
)
from servisflow.services.errors import PermissionDeniedError

pytestmark = pytest.mark.req("NFR-04")

TECH = Actor(staff_id=7, role=Role.TECHNICIAN)


@pytest.mark.req("FR-09")
def test_teknisyen_kendisine_atanmis_is_emrine_erisir():
    require_assigned(TECH, 7)


@pytest.mark.req("FR-09")
@pytest.mark.parametrize("technician_id", [8, None])
def test_teknisyen_baskasinin_ya_da_atanmamis_is_emrine_erisemez(technician_id):
    with pytest.raises(PermissionDeniedError):
        require_assigned(TECH, technician_id)


@pytest.mark.parametrize("role", [Role.MANAGER, Role.ADVISOR])
def test_yonetici_ve_danisman_atamadan_bagimsiz_erisir(role):
    require_assigned(Actor(staff_id=1, role=role), 8)
    require_assigned(Actor(staff_id=1, role=role), None)


@pytest.mark.req("FR-01")
def test_teknisyen_fiyatlandirma_yetkisi_almaz():
    # Fiyatsız pano salt okunurdur; tutar, ödeme ve müşteri taşımaz (FR-08).
    assert permissions_for(Role.TECHNICIAN) == [
        Action.ADD_FINDING,
        Action.CHANGE_STATUS,
        Action.VIEW_WORK_ORDER,
        Action.VIEW_WORKSHOP,
    ]


def test_yonetici_her_eylemi_yapar():
    assert permissions_for(Role.MANAGER) == list(Action)


def test_aktor_degistirilemez():
    with pytest.raises(dataclasses.FrozenInstanceError):
        TECH.role = Role.MANAGER
