"""Plaka, şasi numarası ve telefon normalizasyonu (BR-04, BR-05, BR-06).

Beklenen değerler iş kuralının metninden yazıldı. Kuralın bir girdi aralığı
için geçerli olduğu yerde Hypothesis kullanılır (doğrulama çerçevesi, 3.3/11).
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from servisflow.services.errors import ValidationError
from servisflow.services.vehicles import (
    format_plate,
    normalize_phone,
    normalize_plate,
    normalize_vin,
)

# BR-04: Türk plakasında Ç, Ğ, İ, Ö, Ş, Ü yok; harfler Latin büyük harftir.
PLATE_LETTERS = "ABCDEFGHIJKLMNOPRSTUVYZXWQ"
TURKISH_LETTERS = "çğıöşüÇĞİÖŞÜ"


# --- Plaka (BR-04) ------------------------------------------------------------


@pytest.mark.req("BR-04")
@pytest.mark.parametrize(
    "raw", ["34abc123", "34 ABC 123", "34 abc 123", " 34aBc 1 23 "]
)
def test_farkli_yazilan_plaka_ayni_normalize_plakayi_verir(raw):
    assert normalize_plate(raw) == "34ABC123"


@pytest.mark.req("BR-04")
@pytest.mark.parametrize(
    "raw, valid",
    [
        ("00 A 12", False),  # il kodu alt sınırın altı
        ("01 A 12", True),
        ("81 A 12", True),
        ("82 A 12", False),  # il kodu üst sınırın üstü
        ("34 12", False),  # harf yok
        ("34 ABCD 12", False),  # 4 harf
        ("34 A 1", False),  # 1 rakam
        ("34 A 12345", False),  # 5 rakam
        ("34 ABC 1234", True),
        ("3 AB 12", False),  # il kodu tek hane
    ],
)
def test_turk_plakasi_il_kodu_harf_ve_rakam_sinirlari(raw, valid):
    if valid:
        assert normalize_plate(raw) == "".join(raw.split())
    else:
        with pytest.raises(ValidationError):
            normalize_plate(raw)


@pytest.mark.req("BR-04")
@pytest.mark.parametrize(
    "raw, expected",
    [
        ("34 abi 12", "34ABI12"),  # i → I
        ("34 ABI 12", "34ABI12"),
        ("34 abı 12", None),  # ı Türkçe harftir; sessizce I yapılmaz
        ("34 ABİ 12", None),
        ("34 ABÇ 12", None),
        ("34 aBş 12", None),
    ],
)
def test_turkce_harf_donusumu(raw, expected):
    if expected:
        assert normalize_plate(raw) == expected
    else:
        with pytest.raises(ValidationError):
            normalize_plate(raw)


@pytest.mark.req("BR-04")
@pytest.mark.parametrize(
    "raw, expected",
    [
        ("B AB 1234", "BAB1234"),
        ("zz", "ZZ"),
        ("ABCDEF123456", "ABCDEF123456"),  # 12 karakter
        ("ABCDEF1234567", None),  # 13 karakter
        ("Z", None),
        ("B-AB-1234", "BAB1234"),  # tire, boşluk gibi ayraçtır
        ("B.AB.1234", None),  # nokta ayraç değildir
        ("", None),
    ],
)
def test_yabanci_plaka_bicim_yerine_2_12_harf_ve_rakam(raw, expected):
    if expected:
        assert normalize_plate(raw, foreign=True) == expected
    else:
        with pytest.raises(ValidationError):
            normalize_plate(raw, foreign=True)


@pytest.mark.req("BR-04")
@pytest.mark.parametrize(
    "raw, foreign, expected",
    [
        ("35-XYZ-99", False, "35XYZ99"),
        ("35 - xyz - 99", False, "35XYZ99"),
        ("B-AB-1234", True, "BAB1234"),
    ],
)
def test_aramanin_kabul_ettigi_tireli_yazim_kayitta_da_gecer(raw, foreign, expected):
    assert normalize_plate(raw, foreign=foreign) == expected


@pytest.mark.req("BR-04")
@pytest.mark.parametrize(
    "raw, names, not_names",
    [
        ("34.ABC.123", "tire", "Türkçe"),  # sorun noktadır, Türkçe harf değil
        ("34/ABC/123", "tire", "Türkçe"),
        ("34 ABÇ 12", "Türkçe harf", None),
        ("34 abı 12", "Türkçe harf", None),
    ],
)
def test_reddedilen_plakanin_mesaji_gercek_sorunu_soyler(raw, names, not_names):
    with pytest.raises(ValidationError) as caught:
        normalize_plate(raw)
    message = str(caught.value)
    assert names in message
    if not_names:
        assert not_names not in message
        assert "Ç" not in message


@pytest.mark.req("BR-04")
def test_yabanci_plaka_isaretlenmezse_bicim_denetlenir():
    with pytest.raises(ValidationError):
        normalize_plate("B AB 1234")


turkish_plates = st.builds(
    lambda province, letters, digits: (f"{province:02d}", letters, digits),
    st.integers(1, 81),
    st.text(PLATE_LETTERS, min_size=1, max_size=3),
    st.text("0123456789", min_size=2, max_size=4),
)


def _scatter(draw, text):
    """Metnin harflerini rastgele küçültür ve araya boşluk ya da tire koyar."""
    out = []
    for char in text:
        out.append(char.lower() if draw(st.booleans()) else char)
        out.append(draw(st.sampled_from(["", "", " ", "  ", "-", " - "])))
    return draw(st.sampled_from(["", " "])) + "".join(out)


@pytest.mark.req("BR-04")
@given(st.data(), turkish_plates)
def test_gecerli_her_turk_plakasi_yazimdan_bagimsiz_ayni_normalize_hali_verir(
    data, parts
):
    canonical = "".join(parts)
    written = _scatter(data.draw, canonical)
    assert normalize_plate(written) == canonical
    assert normalize_plate(format_plate(canonical)) == canonical
    assert format_plate(canonical) == " ".join(parts)


@pytest.mark.req("BR-04")
@given(turkish_plates, st.sampled_from(TURKISH_LETTERS), st.booleans())
def test_turkce_harf_iceren_plaka_her_zaman_reddedilir(parts, letter, foreign):
    province, letters, digits = parts
    with pytest.raises(ValidationError):
        normalize_plate(province + letters + letter + digits, foreign=foreign)


# --- Şasi numarası (BR-05) ----------------------------------------------------


@pytest.mark.req("BR-05")
@pytest.mark.parametrize(
    "raw, expected",
    [
        (None, None),
        ("   ", None),
        ("VF1RFB00X56123456", "VF1RFB00X56123456"),
        ("vf1rfb00x56123456", "VF1RFB00X56123456"),
        ("VF1 RFB00X5 6123456", "VF1RFB00X56123456"),
        ("VF1RFB00X5612345", "16"),
        ("VF1RFB00X561234567", "18"),
        ("VF1RFB00I56123456", "I"),
        ("VF1RFB00O56123456", "O"),
        ("VF1RFB00Q56123456", "Q"),
        ("VF1RFB00İ56123456", "Türkçe harf"),
    ],
)
def test_sasi_istege_bagli_17_karakter_i_o_q_yok(raw, expected):
    if expected is None or len(expected) == 17:
        assert normalize_vin(raw) == expected
    else:
        with pytest.raises(ValidationError):
            normalize_vin(raw)


# --- Telefon (BR-06) ----------------------------------------------------------


@pytest.mark.req("BR-06")
@pytest.mark.parametrize(
    "raw, valid",
    [
        ("5321234567", True),
        ("05321234567", True),
        ("0532 123 45 67", True),
        ("(0532) 123-45-67", True),
        ("4321234567", False),  # 5 ile başlamıyor
        ("532123456", False),  # 9 hane
        ("53212345678", False),  # 11 hane
        ("005321234567", False),  # yalnız baştaki tek 0 atılır
        ("+90 532 123 45 67", False),  # + temizlenen karakter değil
        ("532123٤٥٦٧", False),  # Arap-Hint rakamı ASCII değil
        ("", False),
    ],
)
def test_telefon_bicimleri(raw, valid):
    if valid:
        assert normalize_phone(raw) == "5321234567"
    else:
        with pytest.raises(ValidationError):
            normalize_phone(raw)


@pytest.mark.req("BR-06")
@given(st.data(), st.text("0123456789", min_size=9, max_size=9))
def test_bosluk_tire_parantez_ve_bastaki_sifir_temizlenir(data, rest):
    phone = "5" + rest
    separated = "".join(
        digit + data.draw(st.sampled_from(["", " ", "-", "(", ")"])) for digit in phone
    )
    written = data.draw(st.sampled_from(["", "0"])) + separated
    assert normalize_phone(written) == phone


# Boşluk sayılan her karakter (sekme, bölünmez boşluk …) ayıraç gibi temizlenir.
not_separator = st.characters(exclude_characters="0123456789-()").filter(
    lambda char: not char.isspace()
)


@pytest.mark.req("BR-06")
@given(st.text(not_separator, min_size=1))
def test_rakam_ve_ayirac_disinda_karakter_iceren_telefon_reddedilir(junk):
    with pytest.raises(ValidationError):
        normalize_phone("532123" + junk + "4567")
