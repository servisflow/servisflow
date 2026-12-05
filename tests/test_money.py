"""Para, miktar ve KDV hesabı (BR-01, BR-02, BR-03, FR-06, NFR-08).

Örnek değerler BR-03 ve FR-06 metninden alındı. Özellik tabanlı testler
sonucu `Fraction` ile kesin hesaplanan yarım yukarı yuvarlamayla karşılaştırır.
"""

import math
import time
from decimal import Decimal
from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from servisflow.services import money
from servisflow.services.errors import ValidationError
from servisflow.services.money import line_net_kurus, to_kurus, to_x100, vat_kurus

pytestmark = pytest.mark.req("NFR-08")


def half_up(numerator: int) -> int:
    return math.floor(Fraction(numerator, 100) + Fraction(1, 2))


@pytest.mark.req("BR-03")
def test_br03_ornegi_033_x_1001_tl():
    net = line_net_kurus(to_x100(Decimal("0.33")), to_kurus(Decimal("1001")))
    assert net == 33_033
    assert vat_kurus(net, 20) == 6_607


@pytest.mark.req("FR-06")
def test_fr06_ornegi_4680_tl():
    labor = line_net_kurus(to_x100(Decimal("1")), to_kurus(Decimal("1500")))
    part = line_net_kurus(to_x100(Decimal("1")), to_kurus(Decimal("2400")))
    total = labor + part + vat_kurus(labor, 20) + vat_kurus(part, 20)
    assert total == 468_000


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "amount, kurus",
    [("1", 100), ("1000000", 100_000_000), ("1500", 150_000), ("2400.00", 240_000)],
)
def test_tam_tl_kurusa_cevrilir(amount, kurus):
    assert to_kurus(Decimal(amount)) == kurus


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "amount", ["0", "-1", "1000001", "1.50", "0.99", "NaN", "Infinity", "sNaN"]
)
def test_gecersiz_tutar_reddedilir(amount):
    with pytest.raises(ValidationError):
        to_kurus(Decimal(amount))


@pytest.mark.req("BR-02")
@pytest.mark.parametrize("convert", [to_kurus, to_x100, money.hours_to_x100])
@pytest.mark.parametrize("value", ["1E+9999999", "1E-9999999", "-1E+9999999"])
def test_asiri_buyuk_ya_da_kucuk_ustlu_deger_hemen_reddedilir(convert, value):
    started = time.perf_counter()
    with pytest.raises(ValidationError):
        convert(Decimal(value))
    seconds = time.perf_counter() - started
    assert seconds < 0.5


@pytest.mark.req("BR-01")
@pytest.mark.parametrize("amount", [1500.0, 1500, "1500"])
def test_decimal_olmayan_tutar_reddedilir(amount):
    with pytest.raises(ValidationError):
        to_kurus(amount)


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "value, x100", [("0.01", 1), ("1.5", 150), ("0.33", 33), ("1000", 100_000)]
)
def test_miktar_yuzde_birlik_tamsayiya_cevrilir(value, x100):
    assert to_x100(Decimal(value)) == x100


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "value", ["0", "-0.01", "0.001", "1.005", "1000.01", "100000", "NaN", "-Infinity"]
)
def test_gecersiz_miktar_reddedilir(value):
    with pytest.raises(ValidationError):
        to_x100(Decimal(value))


@pytest.mark.req("BR-02")
@pytest.mark.parametrize("value, x100", [("0.01", 1), ("1.5", 150), ("100", 10_000)])
def test_iscilik_suresi_yuzde_birlik_tamsayiya_cevrilir(value, x100):
    assert money.hours_to_x100(Decimal(value)) == x100


@pytest.mark.req("BR-02")
@pytest.mark.parametrize("value", ["0", "0.001", "100.01", "1000", "NaN"])
def test_gecersiz_iscilik_suresi_reddedilir(value):
    with pytest.raises(ValidationError):
        money.hours_to_x100(Decimal(value))


@pytest.mark.req("BR-03")
@pytest.mark.parametrize("rate", [0, 1, 10, 20])
def test_gecerli_kdv_oranlari(rate):
    assert vat_kurus(100_000, rate) == 1_000 * rate


@pytest.mark.req("BR-03")
@pytest.mark.parametrize("rate", [8, 18, -1, 100])
def test_gecersiz_kdv_orani_reddedilir(rate):
    with pytest.raises(ValidationError):
        vat_kurus(100_000, rate)


@pytest.mark.req("BR-03")
@given(
    quantity_x100=st.integers(min_value=1, max_value=100_000),
    unit_price_kurus=st.integers(min_value=1, max_value=100_000_000),
)
def test_matrah_kesin_yarim_yukari_yuvarlanir(quantity_x100, unit_price_kurus):
    # Tam TL fiyatta çarpım hep 100'ün katıdır ve yuvarlama hiç çalışmaz;
    # yuvarlama kuralını sınamak için her kuruş fiyatı denenir.
    assert line_net_kurus(quantity_x100, unit_price_kurus) == half_up(
        quantity_x100 * unit_price_kurus
    )


@pytest.mark.req("BR-03")
@pytest.mark.parametrize(
    "quantity_x100, unit_price_kurus, net", [(1, 50, 1), (1, 49, 0)]
)
def test_matrah_yarim_kurusu_yukari_yuvarlar(quantity_x100, unit_price_kurus, net):
    assert line_net_kurus(quantity_x100, unit_price_kurus) == net


@pytest.mark.req("BR-03")
@given(
    net=st.integers(min_value=0, max_value=10**11),
    rate=st.sampled_from([0, 1, 10, 20]),
)
def test_kdv_kesin_yarim_yukari_yuvarlanir(net, rate):
    assert vat_kurus(net, rate) == half_up(net * rate)


@pytest.mark.req("BR-02")
@given(st.integers(min_value=1, max_value=1_000_000))
def test_her_tam_tl_kurusa_kesin_cevrilir(lira):
    assert to_kurus(Decimal(lira)) == lira * 100


@pytest.mark.req("BR-02")
@given(st.decimals(allow_nan=True, allow_infinity=True))
def test_to_kurus_yalniz_araliktaki_tam_tli_kabul_eder(amount):
    exact = Fraction(amount) if amount.is_finite() else None
    valid = exact is not None and exact.denominator == 1 and 1 <= exact <= 10**6
    if valid:
        assert to_kurus(amount) == int(exact) * 100
    else:
        with pytest.raises(ValidationError):
            to_kurus(amount)


@pytest.mark.req("BR-02")
@given(st.decimals(allow_nan=True, allow_infinity=True))
def test_to_x100_en_fazla_iki_ondaligi_kabul_eder(value):
    exact = Fraction(value) * 100 if value.is_finite() else None
    valid = exact is not None and exact.denominator == 1 and 0 < exact <= 100_000
    if valid:
        assert to_x100(value) == int(exact)
    else:
        with pytest.raises(ValidationError):
            to_x100(value)
