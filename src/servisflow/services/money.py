"""Para, miktar ve KDV hesabı (BR-01, BR-02, BR-03, ADR-003 güncellemesi).

Tutarlar kuruş, miktar ve süre yüzde birlik tamsayıdır (`quantity_x100`).
Hesap yalnız tamsayıyla yapılır; pozitif sayıda yarım yukarı yuvarlama
`(a + 50) // 100` biçimindedir. Bu modülde `float` ve `/` kullanılmaz.
API'den gelen ondalık değer `Decimal` olarak alınır ve büyük sayı hesabı
yapılmadan, basamakları ve üssü okunarak tamsayıya çevrilir.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import ClassVar

from servisflow.repository.codes import VAT_RATES
from servisflow.services.errors import ValidationError

MAX_PRICE_TRY = 1_000_000
PRICE_INVALID = "Tutar 1–1.000.000 TL arası tam TL olmalıdır."
MAX_QUANTITY = 1_000
MAX_HOURS = 100
QUANTITY_INVALID = "Miktar 0,01–1.000 arası olmalı ve en fazla 2 ondalık içermelidir."
HOURS_INVALID = (
    "İşçilik süresi 0,01–100 saat arası olmalı ve en fazla 2 ondalık içermelidir."
)


def _scaled(value: Decimal, places: int, maximum: int, message: str) -> int:
    """`value × 10^places` tamsayısı; 0'dan büyük ve `maximum × 10^places`'i aşmaz.

    Büyüklük önce üsten okunur, sonra `places`'ten sonraki basamakların sıfır
    olduğu denetlenir. `1E+9999999` ya da çok ondalıklı bir değer büyük bir
    tamsayıya açılmadan reddedilir; çevrilen değer en çok birkaç basamaktır.
    """
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValidationError(message)
    sign, digits, exponent = value.as_tuple()
    if sign or value.adjusted() >= len(str(maximum)):
        raise ValidationError(message)
    cut = exponent + places
    if cut < 0:
        if any(digits[cut:]):
            raise ValidationError(message)
        digits, cut = digits[:cut], 0
    scaled = int("".join(map(str, digits)) or "0") * 10**cut
    if not 0 < scaled <= maximum * 10**places:
        raise ValidationError(message)
    return scaled


def to_kurus(try_amount: Decimal) -> int:
    """Tam TL tutarı kuruşa çevirir; aralık dışı ve kuruşlu tutar reddedilir (BR-02)."""
    return _scaled(try_amount, 0, MAX_PRICE_TRY, PRICE_INVALID) * 100


MAX_PAYMENT_TRY = 10_000_000
PAYMENT_INVALID = (
    "Tahsilat tutarı 0'dan büyük olmalı ve en fazla 2 ondalık içermelidir."
)


def payment_kurus(try_amount: Decimal) -> int:
    """Tahsilat tutarını kuruşa çevirir; tam kuruş ve 0'dan büyük (BR-17)."""
    return _scaled(try_amount, 2, MAX_PAYMENT_TRY, PAYMENT_INVALID)


def to_x100(value: Decimal) -> int:
    """Miktarı yüzde birlik tamsayıya çevirir (1,5 -> 150); 0,01–1.000 (BR-02)."""
    return _scaled(value, 2, MAX_QUANTITY, QUANTITY_INVALID)


def hours_to_x100(value: Decimal) -> int:
    """İşçilik süresini yüzde birlik tamsayıya çevirir; 0,01–100 saat (BR-02)."""
    return _scaled(value, 2, MAX_HOURS, HOURS_INVALID)


def line_net_kurus(quantity_x100: int, unit_price_kurus: int) -> int:
    """Kalem matrahı: miktar x birim fiyat, kuruşa yarım yukarı (BR-03)."""
    return (quantity_x100 * unit_price_kurus + 50) // 100


def vat_kurus(net_kurus: int, vat_rate: int) -> int:
    """Kalem KDV'si: matrah x oran, kuruşa yarım yukarı (BR-03)."""
    if vat_rate not in VAT_RATES:
        raise ValidationError("KDV oranı %0, %1, %10 ya da %20 olmalıdır.")
    return (net_kurus * vat_rate + 50) // 100


@dataclass(frozen=True)
class Amounts:
    """Matrah ve KDV, kuruş. Toplam ikisinin toplamıdır; ayrıca saklanmaz."""

    net_kurus: int
    vat_kurus: int
    ZERO: ClassVar["Amounts"]

    @property
    def total_kurus(self) -> int:
        return self.net_kurus + self.vat_kurus

    def __add__(self, other: "Amounts") -> "Amounts":
        return Amounts(
            self.net_kurus + other.net_kurus, self.vat_kurus + other.vat_kurus
        )


Amounts.ZERO = Amounts(0, 0)


def line_amounts(quantity_x100: int, unit_price_kurus: int, vat_rate: int) -> Amounts:
    """Kalemin matrahı ve KDV'si; ikisi de kalem bazında yuvarlanır (BR-03)."""
    net = line_net_kurus(quantity_x100, unit_price_kurus)
    return Amounts(net, vat_kurus(net, vat_rate))
