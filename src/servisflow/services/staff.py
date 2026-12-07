"""Personel yönetimi: ekleme, rol ve uzmanlık değiştirme, pasifleştirme ve
yeniden etkinleştirme (UC-01; FR-02, BR-16).

Personel silinmez, pasifleştirilir; pasif personel yeniden etkinleştirilebilir.
Uzmanlık yalnız teknisyende vardır. Sistemde en az bir aktif yönetici kalır:
rol değişimi ve pasifleştirme bu koşulu tek koşullu güncellemeyle denetler.
Böylece iki yönetici birbirini aynı anda pasifleştirse de biri reddedilir.
"""

from sqlalchemy import ColumnElement, Update, false, func, or_, select, true, update
from sqlalchemy.orm import Session

from servisflow.repository.models import Staff
from servisflow.services.access import Action, Actor, Role, require
from servisflow.services.auth import clean_identity, hash_password
from servisflow.services.clock import Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.sessions import end_all_sessions
from servisflow.services.text import clean_text

NOT_FOUND = "Personel bulunamadı."
USERNAME_TAKEN = "Bu kullanıcı adı zaten kullanılıyor."
LAST_MANAGER = "Sistemde en az bir aktif servis sahibi kalmalıdır."
SPECIALTY_MAX = 50
SPECIALTY_INVALID = f"Uzmanlık en çok {SPECIALTY_MAX} karakter olmalıdır."
SPECIALTY_ROLE = "Uzmanlık yalnız teknisyende girilir."


def _specialty(role: Role, raw: str | None) -> str | None:
    """Boş uzmanlık saklanmaz; dolu uzmanlık yalnız teknisyende kabul edilir."""
    if raw is None or not raw.strip():
        return None
    if role != Role.TECHNICIAN:
        raise ValidationError(SPECIALTY_ROLE)
    return clean_text(raw, 1, SPECIALTY_MAX, SPECIALTY_INVALID)


def list_staff(session: Session, actor: Actor) -> list[Staff]:
    """Bütün personel: önce aktifler, sonra ada göre."""
    require(actor, Action.MANAGE_STAFF)
    return list(
        session.scalars(select(Staff).order_by(Staff.active.desc(), Staff.full_name))
    )


def add_staff(
    session: Session,
    actor: Actor,
    full_name: str,
    username: str,
    role: Role,
    temp_password: str,
    specialty: str | None = None,
) -> Staff:
    """Geçici parolayla personel ekler; ilk girişte parola değişmelidir."""
    require(actor, Action.MANAGE_STAFF)
    name, login = clean_identity(full_name, username)
    clean_specialty = _specialty(Role(role), specialty)
    password_hash = hash_password(temp_password)
    if session.scalar(select(Staff.id).where(Staff.username == login)) is not None:
        raise ConflictError(USERNAME_TAKEN)
    staff = Staff(
        full_name=name,
        username=login,
        password_hash=password_hash,
        role=Role(role),
        must_change_password=True,
        specialty=clean_specialty,
    )
    session.add(staff)
    session.flush()
    return staff


def _get(session: Session, staff_id: int) -> Staff:
    staff = session.get(Staff, staff_id)
    if staff is None:
        raise NotFoundError(NOT_FOUND)
    return staff


def _keeps_a_manager(staff_id: int) -> ColumnElement[bool]:
    """Satır değişse de başka bir aktif yönetici kalıyor mu?"""
    others = (
        select(func.count())
        .where(
            Staff.role == Role.MANAGER,
            Staff.active.is_(true()),
            Staff.id != staff_id,
        )
        .scalar_subquery()
    )
    return or_(Staff.role != Role.MANAGER, Staff.active.is_(false()), others > 0)


def _apply(session: Session, staff: Staff, statement: Update) -> None:
    """Koşullu güncellemeyi çalıştırır; satır değişmediyse ConflictError.

    Koşul aynı UPDATE deyimindedir; okuma ile yazma arasında yarış yoktur.
    """
    result = session.execute(statement.execution_options(synchronize_session=False))
    if result.rowcount == 0:
        raise ConflictError(LAST_MANAGER)
    session.refresh(staff)


def change_role(
    session: Session,
    actor: Actor,
    staff_id: int,
    role: Role,
    specialty: str | None = None,
) -> Staff:
    """Rolü ve teknisyenin uzmanlığını değiştirir; son aktif yöneticinin rolü
    değiştirilemez. Uzmanlık verilmezse teknisyende kalır, başka rolde silinir;
    boş metin uzmanlığı siler."""
    require(actor, Action.MANAGE_STAFF)
    staff = _get(session, staff_id)
    new_role = Role(role)
    if specialty is None:
        new_specialty = staff.specialty if new_role == Role.TECHNICIAN else None
    else:
        new_specialty = _specialty(new_role, specialty)
    condition = true() if new_role == Role.MANAGER else _keeps_a_manager(staff.id)
    _apply(
        session,
        staff,
        update(Staff)
        .where(Staff.id == staff.id, condition)
        .values(role=new_role, specialty=new_specialty),
    )
    return staff


def deactivate(session: Session, clock: Clock, actor: Actor, staff_id: int) -> Staff:
    """Personeli pasifleştirir ve açık oturumlarını bitirir (FR-02, ADR-016).

    Pasif personel giriş yapamaz. Zaten pasifse hiçbir şey değişmez.
    """
    require(actor, Action.MANAGE_STAFF)
    staff = _get(session, staff_id)
    if not staff.active:
        return staff
    _apply(
        session,
        staff,
        update(Staff)
        .where(Staff.id == staff.id, _keeps_a_manager(staff.id))
        .values(active=False),
    )
    end_all_sessions(session, clock, staff.id)
    return staff


def activate(session: Session, actor: Actor, staff_id: int) -> Staff:
    """Pasif personeli yeniden etkinleştirir (BR-16). Oturum açmaz; personel
    yeniden giriş yapar. Zaten aktifse hiçbir şey değişmez. Aktif yönetici
    sayısı yalnız artabilir; son yönetici kuralı etkilenmez."""
    require(actor, Action.MANAGE_STAFF)
    staff = _get(session, staff_id)
    staff.active = True
    session.flush()
    return staff
