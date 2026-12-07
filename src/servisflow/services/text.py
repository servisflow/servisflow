"""Metin girdileri: ad, kullanıcı adı, adres (FR-02), kabuldeki şikâyet (FR-05).

Her metin alanı buradan geçer. Baştaki ve sondaki boşluk atılır, uzunluk
denetlenir. Denetim karakteri (Unicode `Cc`: NUL, ESC, satır sonu) reddedilir:
ekranda görünmez ve SQLite'ın `length()` işlevi NUL'da durduğu için CHECK
kısıtı onu yakalayamaz. Çok satırlı alanda (şikâyet) yalnız satır sonuna izin
verilir; Windows satır sonu (`\\r\\n`) tek `\\n` olur.
"""

import unicodedata

from servisflow.services.errors import ValidationError

CONTROL_CHAR = "Metin, satır sonu gibi görünmeyen denetim karakteri içeremez."
MULTILINE_CONTROL_CHAR = "Metin, görünmeyen denetim karakteri içeremez."


def clean_text(
    value: str | None,
    minimum: int,
    maximum: int,
    message: str,
    multiline: bool = False,
) -> str:
    """Boşluğu atılmış metin; uzunluk dışındaysa `message` ile ValidationError."""
    text = (value or "").strip()
    if multiline:
        text = text.replace("\r\n", "\n")
    if not minimum <= len(text) <= maximum:
        raise ValidationError(message)
    allowed = "\n" if multiline else ""
    if any(c not in allowed and unicodedata.category(c) == "Cc" for c in text):
        raise ValidationError(MULTILINE_CONTROL_CHAR if multiline else CONTROL_CHAR)
    return text
