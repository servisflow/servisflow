"""Giriş ve ilk yönetici (UC-01 alt kümesi; FR-01, ADR-006).

İskelette yalnız giriş ve kurulum vardır; parola değişimi, CAPTCHA üretimi ve
yayın ortamındaki ilk yönetici UC-01'e aittir.

Kurallar (v1'den):
- Parolalar Argon2id ile özetlenir (`argon2-cffi` varsayılanı).
- Olmayan kullanıcı, yanlış parola ve pasif personel aynı mesajı alır.
- Olmayan kullanıcıda da özet doğrulanır; yanıt süresi adı sızdırmaz.
- Hatalı deneme sayısı yalnız `LoginAttempt`'ten, kullanıcı adına göre
  hesaplanır; son başarılı girişten bu yana 3 hatadan sonra CAPTCHA istenir.
"""

import secrets
from functools import cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from servisflow.repository.models import LoginAttempt, Staff
from servisflow.services.access import Role
from servisflow.services.clock import Clock
from servisflow.services.errors import (
    AuthenticationError,
    ConflictError,
    ValidationError,
)

CAPTCHA_AFTER = 3
USERNAME_MIN, USERNAME_MAX = 3, 50
FULL_NAME_MAX = 100
PASSWORD_MIN = 8  # NIST SP 800-63B
PASSWORD_MAX = 128  # Çok uzun parolayla özetleme maliyetini şişirmeyi önler
LOGIN_FAILED = "Kullanıcı adı veya parola hatalı."
CAPTCHA_FAILED = "Robot doğrulaması gerekli."

_hasher = PasswordHasher()


@cache
def _dummy_hash() -> str:
    """Olmayan kullanıcıda da aynı süre harcansın diye karşılaştırılacak özet."""
    return _hasher.hash(secrets.token_urlsafe(16))


def _clean_username(username: str | None) -> str:
    # Saldırganın gönderdiği çok uzun ad tabloyu şişirmesin diye kırpılır (R-11).
    return (username or "").strip()[:USERNAME_MAX]


def hash_password(password: str) -> str:
    if not PASSWORD_MIN <= len(password or "") <= PASSWORD_MAX:
        raise ValidationError(
            f"Parola {PASSWORD_MIN}–{PASSWORD_MAX} karakter olmalıdır."
        )
    return _hasher.hash(password)


def create_first_manager(
    session: Session, full_name: str, username: str, password: str
) -> Staff:
    """Kurulumdaki ilk yönetici; sistemde personel varsa açılmaz (K1, FR-02)."""
    name = (full_name or "").strip()
    login = (username or "").strip()
    if not 1 <= len(name) <= FULL_NAME_MAX:
        raise ValidationError(f"Ad 1–{FULL_NAME_MAX} karakter olmalıdır.")
    if not USERNAME_MIN <= len(login) <= USERNAME_MAX:
        raise ValidationError(
            f"Kullanıcı adı {USERNAME_MIN}–{USERNAME_MAX} karakter olmalıdır."
        )
    password_hash = hash_password(password)
    if session.scalar(select(func.count()).select_from(Staff)):
        raise ConflictError("Sistemde personel var; ilk yönetici zaten açılmış.")
    staff = Staff(
        full_name=name,
        username=login,
        password_hash=password_hash,
        role=Role.MANAGER,
    )
    session.add(staff)
    session.flush()
    return staff


def _last_success_id(session: Session, username: str) -> int:
    last = session.scalar(
        select(func.max(LoginAttempt.id)).where(
            LoginAttempt.username == username, LoginAttempt.success.is_(True)
        )
    )
    return last or 0


def captcha_required(session: Session, username: str) -> bool:
    """Son başarılı girişten bu yana bu ad için en az 3 hatalı deneme var mı?"""
    name = _clean_username(username)
    failures = session.scalar(
        select(func.count()).where(
            LoginAttempt.username == name,
            LoginAttempt.success.is_(False),
            LoginAttempt.id > _last_success_id(session, name),
        )
    )
    return failures >= CAPTCHA_AFTER


def _password_ok(staff: Staff | None, password: str) -> bool:
    try:
        _hasher.verify(staff.password_hash if staff else _dummy_hash(), password or "")
    except (VerificationError, InvalidHashError):
        return False
    return staff is not None and staff.active


def authenticate(
    session: Session,
    clock: Clock,
    username: str,
    password: str,
    captcha_passed: bool,
) -> Staff:
    """Girişi doğrular ve her denemeyi kaydeder.

    CAPTCHA gerekiyorsa ve geçilmediyse doğru parola da kabul edilmez.
    """
    name = _clean_username(username)
    now = clock.now()
    if captcha_required(session, name) and not captcha_passed:
        session.add(LoginAttempt(username=name, attempted_at=now, success=False))
        session.flush()
        raise AuthenticationError(CAPTCHA_FAILED)
    staff = session.scalar(select(Staff).where(Staff.username == name))
    ok = _password_ok(staff, password)
    session.add(LoginAttempt(username=name, attempted_at=now, success=ok))
    if not ok:
        session.flush()
        raise AuthenticationError(LOGIN_FAILED)
    if _hasher.check_needs_rehash(staff.password_hash):
        staff.password_hash = _hasher.hash(password)
    staff.last_login_at = now
    session.flush()
    return staff
