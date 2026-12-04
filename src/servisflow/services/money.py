"""Para, miktar ve KDV hesabı (BR-01, BR-02, BR-03, ADR-003 güncellemesi).

Tutarlar kuruş, miktar ve süre yüzde birlik tamsayıdır (`quantity_x100`).
Hesap yalnız tamsayıyla yapılır; pozitif sayıda yarım yukarı yuvarlama
`(a + 50) // 100` biçimindedir. Bu modülde `float` ve `/` kullanılmaz.
API'den gelen ondalık değer `Decimal` olarak alınır; `Fraction` ona kesin eşittir.
"""

from decimal import Decimal
from fractions import Fraction

from servisflow.repository.codes import VAT_RATES
from servisflow.services.errors import ValidationError

MIN_PRICE_TRY = 1
MAX_PRICE_TRY = 1_000_000
PRICE_INVALID = "Tutar 1–1.000.000 TL arası tam TL olmalıdır."
QUANTITY_INVALID = "Miktar sıfırdan büyük olmalı ve en fazla 2 ondalık içermelidir."


def _exact(value: Decimal, message: str) -> Fraction:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValidationError(message)
    return Fraction(value)


def to_kurus(try_amount: Decimal) -> int:
    """Tam TL tutarı kuruşa çevirir; aralık dışı ve kuruşlu tutar reddedilir (BR-02)."""
    amount = _exact(try_amount, PRICE_INVALID)
    if amount.denominator != 1 or not MIN_PRICE_TRY <= amount <= MAX_PRICE_TRY:
        raise ValidationError(PRICE_INVALID)
    return int(amount) * 100


def to_x100(value: Decimal) -> int:
    """Miktarı ya da süreyi yüzde birlik tamsayıya çevirir (1,5 saat -> 150)."""
    scaled = _exact(value, QUANTITY_INVALID) * 100
    if scaled.denominator != 1 or scaled <= 0:
        raise ValidationError(QUANTITY_INVALID)
    return int(scaled)


def line_net_kurus(quantity_x100: int, unit_price_kurus: int) -> int:
    """Kalem matrahı: miktar x birim fiyat, kuruşa yarım yukarı (BR-03)."""
    return (quantity_x100 * unit_price_kurus + 50) // 100


def vat_kurus(net_kurus: int, vat_rate: int) -> int:
    """Kalem KDV'si: matrah x oran, kuruşa yarım yukarı (BR-03)."""
    if vat_rate not in VAT_RATES:
        raise ValidationError("KDV oranı %0, %1, %10 ya da %20 olmalıdır.")
    return (net_kurus * vat_rate + 50) // 100
