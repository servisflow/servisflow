"""Giriş, CAPTCHA, parola değişimi ve ilk yönetici (UC-01; FR-01, ADR-006).

Kurallar (v1'den):
- Parolalar Argon2id ile özetlenir (`argon2-cffi` varsayılanı).
- Olmayan kullanıcı, yanlış parola ve pasif personel aynı mesajı alır.
- Olmayan kullanıcıda da özet doğrulanır; yanıt süresi adı sızdırmaz.
- Hatalı deneme sayısı yalnız `LoginAttempt`'ten, kullanıcı adına göre
  hesaplanır; son başarılı girişten bu yana 3 hatadan sonra CAPTCHA istenir.
- CAPTCHA, sunucunun ürettiği bir toplama sorusudur. Soru tek kullanımlıktır
  ve 10 dakika geçerlidir; yanıtı yalnız veritabanında durur.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import timedelta
from functools import cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from servisflow.repository.models import CaptchaChallenge, LoginAttempt, Staff
from servisflow.services.access import Role
from servisflow.services.clock import Clock
from servisflow.services.sessions import end_all_sessions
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
CAPTCHA_TTL = timedelta(minutes=10)
CAPTCHA_ANSWER_MAX = 10
LOGIN_FAILED = "Kullanıcı adı veya parola hatalı."
CAPTCHA_FAILED = "Robot doğrulaması gerekli."
CURRENT_PASSWORD_WRONG = "Mevcut parola hatalı."
PASSWORD_UNCHANGED = "Yeni parola mevcut paroladan farklı olmalıdır."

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


def clean_identity(full_name: str, username: str) -> tuple[str, str]:
    """Ad ve kullanıcı adının boşluğunu atar ve uzunluğunu denetler (FR-02)."""
    name = (full_name or "").strip()
    login = (username or "").strip()
    if not 1 <= len(name) <= FULL_NAME_MAX:
        raise ValidationError(f"Ad 1–{FULL_NAME_MAX} karakter olmalıdır.")
    if not USERNAME_MIN <= len(login) <= USERNAME_MAX:
        raise ValidationError(
            f"Kullanıcı adı {USERNAME_MIN}–{USERNAME_MAX} karakter olmalıdır."
        )
    return name, login


def create_first_manager(
    session: Session, full_name: str, username: str, password: str
) -> Staff:
    """Kurulumdaki ilk yönetici; sistemde personel varsa açılmaz (K1, FR-02)."""
    name, login = clean_identity(full_name, username)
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


def _failures(session: Session, name: str) -> int:
    """Son başarılı girişten bu yana bu adın hatalı deneme sayısı."""
    return session.scalar(
        select(func.count()).where(
            LoginAttempt.username == name,
            LoginAttempt.success.is_(False),
            LoginAttempt.id > _last_success_id(session, name),
        )
    )


def captcha_required(session: Session, username: str) -> bool:
    """Son başarılı girişten bu yana bu ad için en az 3 hatalı deneme var mı?"""
    return _failures(session, _clean_username(username)) >= CAPTCHA_AFTER


@dataclass(frozen=True)
class CaptchaQuestion:
    """İstemciye giden soru; yanıt içermez."""

    token: str
    question: str


@dataclass(frozen=True)
class CaptchaReply:
    """İstemcinin girişle gönderdiği soru anahtarı ve yanıtı."""

    token: str
    answer: str


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_captcha(session: Session, clock: Clock) -> CaptchaQuestion:
    """Yeni bir toplama sorusu üretir; süresi geçen soruları siler."""
    now = clock.now()
    session.execute(delete(CaptchaChallenge).where(CaptchaChallenge.expires_at <= now))
    left, right = 1 + secrets.randbelow(9), 1 + secrets.randbelow(9)
    token = secrets.token_urlsafe(32)
    session.add(
        CaptchaChallenge(
            token_hash=_digest(token),
            answer=left + right,
            expires_at=now + CAPTCHA_TTL,
        )
    )
    session.flush()
    return CaptchaQuestion(token=token, question=f"{left} + {right} kaç eder?")


def captcha_for(
    session: Session, clock: Clock, username: str
) -> CaptchaQuestion | None:
    """Bu ad için CAPTCHA gerekiyorsa yeni soru, gerekmiyorsa None.

    Var olan ve olmayan ad aynı yanıtı alır; sayım yalnız ada göredir.
    """
    if not captcha_required(session, username):
        return None
    return new_captcha(session, clock)


def _captcha_solved(session: Session, clock: Clock, reply: CaptchaReply | None) -> bool:
    """Soruyu siler ve yanıtı denetler; aynı soru ikinci kez kullanılamaz.

    Silme ve okuma tek deyimdir: aynı anahtarla gelen eş zamanlı denemelerden
    yalnız satırı silen deneme yanıtı görür, diğerleri satırı bulamaz.
    """
    if reply is None or not reply.token:
        return False
    row = session.execute(
        delete(CaptchaChallenge)
        .where(CaptchaChallenge.token_hash == _digest(reply.token))
        .returning(CaptchaChallenge.answer, CaptchaChallenge.expires_at)
    ).first()
    if row is None:
        return False
    given = (reply.answer or "").strip()[:CAPTCHA_ANSWER_MAX]
    return row.expires_at > clock.now() and hmac.compare_digest(
        given.encode(), str(row.answer).encode()
    )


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
    captcha: CaptchaReply | None = None,
) -> Staff:
    """Girişi doğrular ve her denemeyi kaydeder.

    CAPTCHA gerekiyorsa ve doğru yanıtlanmadıysa doğru parola da kabul edilmez.

    Deneme, sayımdan önce hatalı olarak yazılır. SQLite'ta aynı anda tek yazan
    işlem olur: bu kayıt, işlem bitene kadar aynı anda gelen denemeleri
    bekletir. Sayım ve parola denetimi böylece sıraya girer; eş zamanlı
    denemeler de CAPTCHA'sız 3 hatalı denemeyi aşamaz (ADR-006).
    """
    name = _clean_username(username)
    now = clock.now()
    attempt = LoginAttempt(username=name, attempted_at=now, success=False)
    session.add(attempt)
    session.flush()
    # Sayım bu denemeyi de içerir; öncesinde 3 hata varsa CAPTCHA gerekir.
    if _failures(session, name) > CAPTCHA_AFTER and not _captcha_solved(
        session, clock, captcha
    ):
        raise AuthenticationError(CAPTCHA_FAILED)
    staff = session.scalar(select(Staff).where(Staff.username == name))
    if not _password_ok(staff, password):
        raise AuthenticationError(LOGIN_FAILED)
    attempt.success = True
    if _hasher.check_needs_rehash(staff.password_hash):
        staff.password_hash = _hasher.hash(password)
    staff.last_login_at = now
    session.flush()
    return staff


def change_password(
    session: Session,
    clock: Clock,
    staff_id: int,
    current_password: str,
    new_password: str,
) -> Staff:
    """Personelin kendi parolasını değiştirir (FR-02, ADR-016).

    Geçici parolayla ilk girişte de aynı yol kullanılır. Değişimden sonra
    personelin bütün oturumları biter; "parola değişmeli" bayrağı kalkar.
    """
    staff = session.get(Staff, staff_id)
    try:
        _hasher.verify(staff.password_hash, current_password or "")
    except (VerificationError, InvalidHashError):
        raise ValidationError(CURRENT_PASSWORD_WRONG) from None
    if new_password == current_password:
        raise ValidationError(PASSWORD_UNCHANGED)
    staff.password_hash = hash_password(new_password)
    staff.must_change_password = False
    end_all_sessions(session, clock, staff.id)
    session.flush()
    return staff
