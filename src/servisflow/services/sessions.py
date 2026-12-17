"""Personel oturumu ve CSRF değeri (ADR-016, NFR-14, R-06).

Oturum anahtarı ve CSRF değeri `secrets.token_urlsafe(32)` ile üretilir.
Veritabanında anahtarın yalnız SHA-256 özeti durur. Personel her istekte
yeniden okunur; pasifleştirilen personelin açık oturumu hemen geçersizdir.
Geçici parolası olan personel parolasını değiştirene kadar iş yapamaz:
`resolve_actor` onu reddeder, `resolve_staff` (parola değişimi, çıkış) kabul eder.
"""

import hashlib
import hmac
import secrets
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from servisflow.repository.models import Staff, StaffSession
from servisflow.services.access import Actor, Role
from servisflow.services.clock import Clock
from servisflow.services.errors import AuthenticationError, PermissionDeniedError

SESSION_TTL = timedelta(hours=12)
SESSION_ENDED = "Oturumunuz sona erdi. Lütfen yeniden giriş yapın."
CSRF_FAILED = "İstek doğrulanamadı. Sayfayı yenileyip yeniden deneyin."
PASSWORD_CHANGE_REQUIRED = "Devam etmek için önce geçici parolanızı değiştirin."


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _find(session: Session, token: str | None) -> StaffSession | None:
    if not token:
        return None
    return session.scalar(
        select(StaffSession).where(StaffSession.token_hash == _digest(token))
    )


def start_session(session: Session, clock: Clock, staff: Staff) -> tuple[str, str]:
    """Yeni oturum açar; (oturum anahtarı, CSRF değeri) döndürür."""
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    now = clock.now()
    session.add(
        StaffSession(
            staff_id=staff.id,
            token_hash=_digest(token),
            csrf_token=csrf,
            created_at=now,
            expires_at=now + SESSION_TTL,
        )
    )
    session.flush()
    return token, csrf


def resolve_staff(session: Session, clock: Clock, token: str | None) -> Staff:
    """Geçerli oturumun personeli; bilinmeyen, biten, süresi dolan ya da pasif
    personelin oturumunda aynı AuthenticationError."""
    row = _find(session, token)
    if row is None or row.ended_at is not None or row.expires_at <= clock.now():
        raise AuthenticationError(SESSION_ENDED)
    staff = session.get(Staff, row.staff_id)
    if not staff.active:
        raise AuthenticationError(SESSION_ENDED)
    return staff


def resolve_actor(session: Session, clock: Clock, token: str | None) -> Actor:
    """İş yapacak personel; geçici parolası değişmemişse reddedilir (FR-02)."""
    staff = resolve_staff(session, clock, token)
    if staff.must_change_password:
        raise PermissionDeniedError(PASSWORD_CHANGE_REQUIRED)
    return Actor(staff_id=staff.id, role=Role(staff.role))


def verify_csrf(session: Session, token: str | None, csrf_header: str | None) -> None:
    """Başlıktaki değer oturumun CSRF değerine eşit olmalı (çift gönderim).

    Oturum çerezi yoksa ya da bilinmiyorsa CSRF'in koruyacağı oturum yoktur;
    istek oturum hatasıyla (401) reddedilir ve ön yüz girişe döner.
    """
    row = _find(session, token)
    if row is None:
        raise AuthenticationError(SESSION_ENDED)
    if not csrf_header:
        raise PermissionDeniedError(CSRF_FAILED)
    if not hmac.compare_digest(row.csrf_token.encode(), csrf_header.encode()):
        raise PermissionDeniedError(CSRF_FAILED)


def end_session(session: Session, clock: Clock, token: str | None) -> None:
    """Çıkış: oturumu bitirir; zaten bitmişse dokunmaz."""
    row = _find(session, token)
    if row is not None and row.ended_at is None:
        row.ended_at = clock.now()
        session.flush()


def end_all_sessions(session: Session, clock: Clock, staff_id: int) -> None:
    """Parola değişiminde ve pasifleştirmede personelin açık oturumlarını bitirir."""
    session.execute(
        update(StaffSession)
        .where(StaffSession.staff_id == staff_id, StaffSession.ended_at.is_(None))
        .values(ended_at=clock.now())
    )
