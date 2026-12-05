"""Tek satırlık metin girdileri: ad, kullanıcı adı, adres (FR-02).

Her metin alanı buradan geçer. Baştaki ve sondaki boşluk atılır, uzunluk
denetlenir. Denetim karakteri (Unicode `Cc`: NUL, ESC, satır sonu) reddedilir:
ekranda görünmez ve SQLite'ın `length()` işlevi NUL'da durduğu için CHECK
kısıtı onu yakalayamaz.
"""

import unicodedata

from servisflow.services.errors import ValidationError

CONTROL_CHAR = "Metin, satır sonu gibi görünmeyen denetim karakteri içeremez."


def clean_text(value: str | None, minimum: int, maximum: int, message: str) -> str:
    """Boşluğu atılmış metin; uzunluk dışındaysa `message` ile ValidationError."""
    text = (value or "").strip()
    if not minimum <= len(text) <= maximum:
        raise ValidationError(message)
    if any(unicodedata.category(char) == "Cc" for char in text):
        raise ValidationError(CONTROL_CHAR)
    return text
