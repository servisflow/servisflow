"""Servis bilgileri ve varsayılanlar (UC-01; FR-02, BR-02, BR-03).

Ayarlar tek satırdır (K1). Kurulumdan sonra satır yoktur; ilk kayıt onu açar.
Telefon BR-06'daki gibi temizlenir (boşluk, tire, parantez, baştaki 0), ama
servis sabit hat da kullanabilir: 10 hane, 0 ile başlamaz.
"""

import re
from decimal import Decimal

from sqlalchemy.orm import Session

from servisflow.repository.codes import VAT_RATES
from servisflow.repository.models import ShopSettings
from servisflow.services.access import Action, Actor, require
from servisflow.services.errors import ValidationError
from servisflow.services.money import to_kurus
from servisflow.services.text import clean_text

NAME_MAX = 100
ADDRESS_MAX = 200
NAME_INVALID = f"Servis adı 1–{NAME_MAX} karakter olmalıdır."
ADDRESS_INVALID = f"Adres 1–{ADDRESS_MAX} karakter olmalıdır."
PHONE_INVALID = "Telefon 10 haneli olmalıdır (ör. 0212 555 00 00)."
VAT_INVALID = "KDV oranı %0, %1, %10 ya da %20 olmalıdır."
_PHONE_SEPARATORS = re.compile(r"[\s\-()]")
_PHONE = re.compile(r"[1-9][0-9]{9}")


def normalize_shop_phone(raw: str) -> str:
    """Ayırıcıları ve baştaki 0'ı atar; sonuç 0 ile başlamayan 10 hanedir."""
    digits = _PHONE_SEPARATORS.sub("", raw or "")
    if digits.startswith("0"):
        digits = digits[1:]
    if not _PHONE.fullmatch(digits):
        raise ValidationError(PHONE_INVALID)
    return digits


def shop_name(session: Session) -> str | None:
    """Servisin adı; ayarlar kaydedilmediyse None. Her personelin kabuğu yazar."""
    settings = session.get(ShopSettings, 1)
    return None if settings is None else settings.name


def get_settings(session: Session, actor: Actor) -> ShopSettings | None:
    """Kayıtlı ayarlar; henüz kaydedilmediyse None."""
    require(actor, Action.MANAGE_SETTINGS)
    return session.get(ShopSettings, 1)


def update_settings(
    session: Session,
    actor: Actor,
    name: str,
    phone: str,
    address: str,
    hourly_rate_try: Decimal,
    default_vat_rate: int,
) -> ShopSettings:
    """Ayarları kaydeder; satır yoksa açar. Saat ücreti tam TL'dir (BR-02)."""
    require(actor, Action.MANAGE_SETTINGS)
    clean_name = clean_text(name, 1, NAME_MAX, NAME_INVALID)
    clean_phone = normalize_shop_phone(phone)
    clean_address = clean_text(address, 1, ADDRESS_MAX, ADDRESS_INVALID)
    hourly_rate_kurus = to_kurus(hourly_rate_try)
    if default_vat_rate not in VAT_RATES:
        raise ValidationError(VAT_INVALID)
    settings = session.get(ShopSettings, 1) or ShopSettings(id=1)
    settings.name = clean_name
    settings.phone = clean_phone
    settings.address = clean_address
    settings.hourly_rate_kurus = hourly_rate_kurus
    settings.default_vat_rate = default_vat_rate
    session.add(settings)
    session.flush()
    return settings
