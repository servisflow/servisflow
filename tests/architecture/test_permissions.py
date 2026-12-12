"""PERMISSIONS, gereksinimlerdeki rol ve yetki matrisinin birebir kodudur (ADR-009).

Beklenen matris gereksinimler.md Bölüm 3'ten elle yazıldı; koddan hesaplanmaz.
"""

import pytest

from servisflow.services.access import (
    PERMISSIONS,
    Action,
    Actor,
    Role,
    require,
)
from servisflow.services.errors import PermissionDeniedError

pytestmark = pytest.mark.req("NFR-04")

M, A, T = "manager", "advisor", "technician"

EXPECTED = {
    # Personel ekleme, rol değiştirme, pasifleştirme
    "manage_staff": {M},
    # Servis bilgileri ve varsayılanlar (saat ücreti, KDV)
    "manage_settings": {M},
    # Arama, araç ve müşteri kaydı, araç kartı
    "manage_vehicles": {M, A},
    # Araç kabulü
    "create_intake": {M, A},
    # İş emri: teknisyen atama, kalem ekleme, fiyatlandırma
    "manage_work_order": {M, A},
    # Bulgu ekleme ve fiyatsız kalem önerme (teknisyen: atandığı iş emrinde)
    "add_finding": {M, A, T},
    # Onay isteme; telefonla alınan kararı kaydetme
    "request_approval": {M, A},
    # Durum geçişi (BR-12'ye göre; ayrıntı TRANSITIONS'ta)
    "change_status": {M, A, T},
    # Atölye panosu
    "view_board": {M, A},
    # Teslim ve kapanış
    "close_work_order": {M, A},
    # Matriste satır değil; FR-09: teknisyen kendi iş emrini açar
    "view_work_order": {M, A, T},
    # Tahsilat alma
    "record_payment": {M, A},
    # Tahsilatın ters kaydı
    "reverse_payment": {M},
    "issue_invoice": {M, A},
    "manage_appointments": {M, A},
    "view_reports": {M},
    "view_workshop": {M, A, T},
}


def test_her_eylemin_yetki_satiri_var():
    assert set(PERMISSIONS) == set(Action)


def test_yetki_matrisi_gereksinimlerle_ayni():
    actual = {
        action.value: {str(r) for r in roles} for action, roles in PERMISSIONS.items()
    }
    assert actual == EXPECTED


CELLS = [
    (action, role, role in roles)
    for action, roles in EXPECTED.items()
    for role in (M, A, T)
]


@pytest.mark.parametrize("action, role, allowed", CELLS)
def test_her_hucre_require_ile_uygulanir(action, role, allowed):
    actor = Actor(staff_id=1, role=Role(role))
    if allowed:
        require(actor, Action(action))
    else:
        with pytest.raises(PermissionDeniedError):
            require(actor, Action(action))
