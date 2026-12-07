"""Servis bilgileri, fatura bilgileri ve varsayılanlar (UC-01; FR-02, BR-02, BR-03,
BR-20, BR-28, BR-29).

Ayarlar tek satırdır (K1). Kurulumdan sonra satır yoktur; ilk kayıt onu açar.
Telefon BR-06'daki gibi temizlenir (boşluk, tire, parantez, baştaki 0), ama
servis sabit hat da kullanabilir: 10 hane, 0 ile başlamaz. Fatura bilgileri,
il ve ilçe isteğe bağlıdır; boş bırakılan alan silinir. VKN ekranda ve API
yanıtında maskelidir (BR-20); bu yüzden VKN verilmezse kayıtlı VKN değişmez.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from servisflow.repository.codes import VAT_RATES, PromiseDefault
from servisflow.repository.models import ShopSettings, Staff
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import Clock
from servisflow.services.errors import ValidationError
from servisflow.services.intake import next_work_order_number
from servisflow.services.money import to_kurus
from servisflow.services.text import clean_text

__all__ = ["PromiseDefault"]

NAME_MAX = 100
ADDRESS_MAX = 200
CITY_MAX = 100
LEGAL_NAME_MAX = 200
TAX_OFFICE_MAX = 100
NAME_INVALID = f"Servis adı 1–{NAME_MAX} karakter olmalıdır."
ADDRESS_INVALID = f"Adres 1–{ADDRESS_MAX} karakter olmalıdır."
CITY_INVALID = f"İl ve ilçe en çok {CITY_MAX} karakter olmalıdır."
LEGAL_NAME_INVALID = f"Ticari unvan en çok {LEGAL_NAME_MAX} karakter olmalıdır."
TAX_OFFICE_INVALID = f"Vergi dairesi en çok {TAX_OFFICE_MAX} karakter olmalıdır."
PHONE_INVALID = "Telefon 10 haneli olmalıdır (ör. 0212 555 00 00)."
VAT_INVALID = "KDV oranı %0, %1, %10 ya da %20 olmalıdır."
# Mesaj numarayı içermez; numara sunucu günlüğüne yazılmaz (BR-20).
VKN_INVALID = "VKN 10 haneli olmalı ve denetim basamağı tutmalıdır."
PREFIX_INVALID = "Fatura seri öneki 3 karakter olmalıdır: büyük harf (A–Z) ya da rakam."
PROMISE_INVALID = "Teslim sözü varsayılanı geçersiz."
_PHONE_SEPARATORS = re.compile(r"[\s\-()]")
_PHONE = re.compile(r"[1-9][0-9]{9}")
_VKN = re.compile(r"[0-9]{10}")
_PREFIX = re.compile(r"[A-Z0-9]{3}")


def normalize_shop_phone(raw: str) -> str:
    """Ayırıcıları ve baştaki 0'ı atar; sonuç 0 ile başlamayan 10 hanedir."""
    digits = _PHONE_SEPARATORS.sub("", raw or "")
    if digits.startswith("0"):
        digits = digits[1:]
    if not _PHONE.fullmatch(digits):
        raise ValidationError(PHONE_INVALID)
    return digits


def valid_vkn(number: str) -> bool:
    """VKN'nin resmî denetim basamağı (BR-20): ilk 9 hanenin ağırlıklı toplamı.

    Algoritma python-stdnum `stdnum.tr.vkn` ile aynıdır; örnek: 4540536920.
    """
    if not _VKN.fullmatch(number):
        return False
    total = 0
    for weight, digit in enumerate(reversed(number[:9]), 1):
        shifted = (int(digit) + weight) % 10
        if shifted:
            total += (shifted * 2**weight) % 9 or 9
    return (10 - total) % 10 == int(number[9])


def mask_vkn(number: str) -> str:
    """İlk hane ve son iki hane açık, diğerleri • (BR-20): 4•••••••20."""
    return number[0] + "•" * (len(number) - 3) + number[-2:]


def shop_name(session: Session) -> str | None:
    """Servisin adı; ayarlar kaydedilmediyse None. Her personelin kabuğu yazar."""
    settings = session.get(ShopSettings, 1)
    return None if settings is None else settings.name


@dataclass(frozen=True)
class ShopContact:
    name: str | None
    phone: str | None


def public_contact(session: Session) -> ShopContact:
    """Servisin adı ve telefonu; oturumsuz müşteri sayfası geçersiz linkte
    yalnız bunu gösterir (UC-06 4a, BR-11). İş emri bilgisi içermez."""
    settings = session.get(ShopSettings, 1)
    if settings is None:
        return ShopContact(name=None, phone=None)
    return ShopContact(name=settings.name, phone=settings.phone)


@dataclass(frozen=True)
class SettingsView:
    """Ekranın okuduğu ayarlar: kayıt, son kaydedenin adı, sıradaki numara."""

    settings: ShopSettings | None
    updated_by_name: str | None
    next_work_order_number: str


def get_settings(session: Session, actor: Actor) -> ShopSettings | None:
    """Kayıtlı ayarlar; henüz kaydedilmediyse None."""
    require(actor, Action.MANAGE_SETTINGS)
    return session.get(ShopSettings, 1)


def settings_view(session: Session, clock: Clock, actor: Actor) -> SettingsView:
    """Ayarlar, son kaydeden ve sıradaki iş emri numarası (FR-02).

    Numara yalnız gösterilir; numaralama kabulde yapılır (yıl başında 0001)."""
    require(actor, Action.MANAGE_SETTINGS)
    settings = session.get(ShopSettings, 1)
    saver = (
        session.get(Staff, settings.updated_by_id)
        if settings is not None and settings.updated_by_id is not None
        else None
    )
    return SettingsView(
        settings=settings,
        updated_by_name=None if saver is None else saver.full_name,
        next_work_order_number=next_work_order_number(session, clock.now()),
    )


def _optional(raw: str | None, high: int, message: str) -> str | None:
    """Boş ya da yalnız boşluklu metin alanı siler; dolu metin denetlenir."""
    if raw is None or not raw.strip():
        return None
    return clean_text(raw, 1, high, message)


def _vkn(raw: str | None, current: str | None) -> str | None:
    """None kayıtlı VKN'yi korur (ekran maskeli değeri bilir); boş metin siler."""
    if raw is None:
        return current
    digits = raw.replace(" ", "")
    if not digits:
        return None
    if not valid_vkn(digits):
        raise ValidationError(VKN_INVALID)
    return digits


def _prefix(raw: str | None) -> str | None:
    """Seri öneki büyük harfe çevrilir; 3 karakter A–Z ya da 0–9 (BR-29)."""
    if raw is None or not raw.strip():
        return None
    prefix = raw.strip().upper()
    if not _PREFIX.fullmatch(prefix):
        raise ValidationError(PREFIX_INVALID)
    return prefix


def _promise(raw: str) -> PromiseDefault:
    try:
        return PromiseDefault(raw)
    except ValueError:
        raise ValidationError(PROMISE_INVALID) from None


def update_settings(
    session: Session,
    clock: Clock,
    actor: Actor,
    name: str,
    phone: str,
    address: str,
    hourly_rate_try: Decimal,
    default_vat_rate: int,
    city_district: str | None = None,
    legal_name: str | None = None,
    tax_office: str | None = None,
    vkn: str | None = None,
    invoice_prefix: str | None = None,
    promise_default: str = PromiseDefault.NONE,
) -> ShopSettings:
    """Ayarları kaydeder; satır yoksa açar. Saat ücreti tam TL'dir (BR-02).

    Bütün alanlar yazılmadan önce denetlenir; bir alan geçersizse kayıt
    değişmez. Kaydeden ve zamanı saklanır."""
    require(actor, Action.MANAGE_SETTINGS)
    if default_vat_rate not in VAT_RATES:
        raise ValidationError(VAT_INVALID)
    current = session.get(ShopSettings, 1)
    values = {
        "name": clean_text(name, 1, NAME_MAX, NAME_INVALID),
        "phone": normalize_shop_phone(phone),
        "address": clean_text(address, 1, ADDRESS_MAX, ADDRESS_INVALID),
        "hourly_rate_kurus": to_kurus(hourly_rate_try),
        "default_vat_rate": default_vat_rate,
        "city_district": _optional(city_district, CITY_MAX, CITY_INVALID),
        "legal_name": _optional(legal_name, LEGAL_NAME_MAX, LEGAL_NAME_INVALID),
        "tax_office": _optional(tax_office, TAX_OFFICE_MAX, TAX_OFFICE_INVALID),
        "vkn": _vkn(vkn, None if current is None else current.vkn),
        "invoice_prefix": _prefix(invoice_prefix),
        "promise_default": _promise(promise_default),
        "updated_by_id": actor.staff_id,
        "updated_at": clock.now(),
    }
    settings = current or ShopSettings(id=1)
    for field, value in values.items():
        setattr(settings, field, value)
    session.add(settings)
    session.flush()
    return settings
