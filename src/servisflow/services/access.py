"""Rol ve yetki denetimi (ADR-009, NFR-04).

`PERMISSIONS`, gereksinimlerdeki rol ve yetki matrisinin (Bölüm 3) satır satır
kodudur. Personel ekranlarına hizmet eden her servis fonksiyonu `actor` alır
ve ilk iş `require(actor, Action.X)` çağırır. Teknisyen ayrıca yalnız kendisine
atanmış iş emrinde çalışır (`require_assigned`).
"""

from dataclasses import dataclass
from enum import Enum, StrEnum

from servisflow.repository.codes import Role
from servisflow.services.errors import PermissionDeniedError

PERMISSION_DENIED = "Bu işlem için yetkiniz yok."


class Action(StrEnum):
    MANAGE_STAFF = "manage_staff"
    MANAGE_SETTINGS = "manage_settings"
    MANAGE_VEHICLES = "manage_vehicles"
    CREATE_INTAKE = "create_intake"
    MANAGE_WORK_ORDER = "manage_work_order"
    ADD_FINDING = "add_finding"
    REQUEST_APPROVAL = "request_approval"
    CHANGE_STATUS = "change_status"
    VIEW_BOARD = "view_board"
    CLOSE_WORK_ORDER = "close_work_order"
    VIEW_WORK_ORDER = "view_work_order"
    RECORD_PAYMENT = "record_payment"
    REVERSE_PAYMENT = "reverse_payment"
    ISSUE_INVOICE = "issue_invoice"
    MANAGE_APPOINTMENTS = "manage_appointments"
    VIEW_REPORTS = "view_reports"
    VIEW_WORKSHOP = "view_workshop"


_ALL = frozenset(Role)
_DESK = frozenset({Role.MANAGER, Role.ADVISOR})
_MANAGER = frozenset({Role.MANAGER})

PERMISSIONS: dict[Action, frozenset[Role]] = {
    Action.MANAGE_STAFF: _MANAGER,
    Action.MANAGE_SETTINGS: _MANAGER,
    Action.MANAGE_VEHICLES: _DESK,
    Action.CREATE_INTAKE: _DESK,
    Action.MANAGE_WORK_ORDER: _DESK,
    Action.ADD_FINDING: _ALL,
    Action.REQUEST_APPROVAL: _DESK,
    Action.CHANGE_STATUS: _ALL,
    Action.VIEW_BOARD: _DESK,
    Action.CLOSE_WORK_ORDER: _DESK,
    # Matriste satır değildir: FR-09'a göre teknisyen kendi iş emrini açar;
    # yönetici ve danışman iş emrini zaten yönetir.
    Action.VIEW_WORK_ORDER: _ALL,
    # Tahsilatı danışman alır; yanlış tahsilatın ters kaydını yalnız servis
    # sahibi yapar (BR-18, UC-09 3a).
    Action.RECORD_PAYMENT: _DESK,
    Action.REVERSE_PAYMENT: _MANAGER,
    # Fatura oluşturma ve gönderme (rol matrisi, FR-18).
    Action.ISSUE_INVOICE: _DESK,
    # Randevu ekleme, değiştirme, "Gelmedi" işaretleme (rol matrisi, FR-16).
    Action.MANAGE_APPOINTMENTS: _DESK,
    # Raporlar ve yönetici panosu yalnız servis sahibine açıktır (UC-10 1a).
    Action.VIEW_REPORTS: _MANAGER,
    # Salt okunur, fiyatsız atölye panosu ve TV modu (FR-08, FR-24): teknisyen
    # de görür; tutar, ödeme ve müşteri yoktur (kullanıcı kararı, 07.12.2026).
    Action.VIEW_WORKSHOP: _ALL,
}


@dataclass(frozen=True)
class Actor:
    """Oturumdan kurulan personel kimliği; rol her istekte veritabanından okunur."""

    staff_id: int
    role: Role


class System(Enum):
    """Kişi olmayan tetikleyici: onay sonrası ve kapanış geçişleri (ADR-010)."""

    SYSTEM = "system"


SYSTEM = System.SYSTEM


def require(actor: Actor, action: Action) -> None:
    if actor.role not in PERMISSIONS[action]:
        raise PermissionDeniedError(PERMISSION_DENIED)


def require_assigned(actor: Actor, technician_id: int | None) -> None:
    """Teknisyen yalnız kendisine atanmış iş emrine erişir (FR-09, NFR-04)."""
    if actor.role == Role.TECHNICIAN and technician_id != actor.staff_id:
        raise PermissionDeniedError(PERMISSION_DENIED)


def permissions_for(role: Role) -> list[Action]:
    """Rolün yapabildiği eylemler; ön yüz yalnız düğme göstermek için kullanır."""
    return [action for action in Action if role in PERMISSIONS[action]]
