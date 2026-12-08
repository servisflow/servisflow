"""Metin alanında denetim karakteri yok (FR-02, FR-05, FR-06, FR-10, BR-12).

Her metin alanı `clean_text`'ten geçer. Unicode `Cc` sınıfındaki 65 karakterin
ve `Cf` sınıfındaki görünmeyen biçim karakterlerinin (sıfır genişlikli
boşluk, BOM, yön değiştirme) her biri başta, ortada ve sonda denenir. Biçim
karakteri boşluk sayılmaz; kırpmada kalır ve "\\u200b" gibi görünmez bir ad
ya da metni ters çeviren bir ad yazılırdı. Sekme, satır sonu ve `\\x1c`–`\\x1f`
gibi karakterler Python'da boşluk sayılır; baştaki ve sondaki boşluk
atılmadan önce denetlenmezlerse kaybolur ve metin geçer. Çok satırlı alanda
yalnız satır sonu (`\\n`, `\\r\\n`) kabul edilir.
"""

import sys
import unicodedata

import pytest

from servisflow.services.errors import ValidationError
from servisflow.services.text import clean_text

CONTROL = [chr(c) for c in range(0x100) if unicodedata.category(chr(c)) == "Cc"]
FORMAT = [
    chr(c) for c in range(sys.maxunicode + 1) if unicodedata.category(chr(c)) == "Cf"
]
POSITIONS = {"baş": "{}abc", "orta": "a{}bc", "son": "abc{}"}
LENGTH = "1–50 karakter"


def accepted(value, **mode):
    """Metin denetim karakteri yüzünden reddedilmezse doğru döner."""
    try:
        clean_text(value, 1, 50, LENGTH, **mode)
    except ValidationError as error:
        return str(error) == LENGTH
    return True


def test_denetim_karakteri_listesi_tamdir():
    assert len(CONTROL) == 65 and {"\t", "\n", "\r", "\x1f", "\x85"} <= set(CONTROL)


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("collapse", [False, True])
def test_tek_satirli_alan_her_denetim_karakterini_her_yerde_reddeder(collapse):
    wrong = [
        (char, place)
        for char in CONTROL
        for place, form in POSITIONS.items()
        if accepted(form.format(char), collapse=collapse)
    ]
    assert wrong == []


@pytest.mark.req("FR-05")
def test_cok_satirli_alan_yalniz_satir_sonunu_kabul_eder():
    wrong = [
        (char, place)
        for char in CONTROL
        if char != "\n"
        for place, form in POSITIONS.items()
        if accepted(form.format(char), multiline=True)
    ]
    assert wrong == []


@pytest.mark.req("FR-05")
def test_cok_satirli_alanda_satir_sonu_kalir_kenardaki_atilir():
    assert clean_text("\r\nab\r\ncd\n", 1, 50, LENGTH, True) == "ab\ncd"


@pytest.mark.req("FR-04")
def test_tek_satirli_alanda_bosluklar_teke_iner():
    assert clean_text("  Elif   Örnek ", 1, 50, LENGTH, collapse=True) == "Elif Örnek"
    assert clean_text("  Elif   Örnek ", 1, 50, LENGTH) == "Elif   Örnek"


def test_bicim_karakteri_listesi_gorunmeyenleri_icerir():
    assert {"\u200b", "\u200d", "\ufeff", "\u202e", "\xad"} <= set(FORMAT)


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("mode", [{}, {"collapse": True}, {"multiline": True}])
def test_her_alan_gorunmeyen_bicim_karakterini_her_yerde_reddeder(mode):
    wrong = [
        (char, place)
        for char in FORMAT
        for place, form in POSITIONS.items()
        if accepted(form.format(char), **mode)
    ]
    assert wrong == []
