"""Metin girdileri: ad, kullanıcı adı, adres (FR-02), kabuldeki şikâyet (FR-05).

Her metin alanı buradan geçer. Denetim karakteri (Unicode `Cc`: NUL, ESC,
sekme, satır sonu) reddedilir: ekranda görünmez ve SQLite'ın `length()`
işlevi NUL'da durduğu için CHECK kısıtı onu yakalayamaz. Görünmeyen biçim
karakteri (Unicode `Cf`: sıfır genişlikli boşluk, BOM, yön değiştirme) de
reddedilir: boşluk sayılmadığı için kırpılmaz; görünmez bir ad ya da başka
metni ters çeviren bir ad yazılırdı. Çok satırlı alanda
(şikâyet, not) yalnız satır sonuna izin verilir; Windows satır sonu
(`\\r\\n`) tek `\\n` olur.

Denetim, boşluk atılmadan önce yapılır. Sekme, satır sonu ve `\\x1c`–`\\x1f`
Python'da boşluk sayılır; önce boşluk atılsaydı kenarda kaybolur, teke
indirmede boşluğa dönerlerdi. Bu yüzden servis metni kendisi kırpmaz ya da
teke indirmez; `collapse` ile `clean_text`'e bırakır.
"""

import unicodedata

from servisflow.services.errors import ValidationError

HIDDEN = ("Cc", "Cf")  # denetim ve biçim karakteri
CONTROL_CHAR = "Metin, satır sonu gibi görünmeyen denetim karakteri içeremez."
MULTILINE_CONTROL_CHAR = "Metin, görünmeyen denetim karakteri içeremez."


def clean_text(
    value: str | None,
    minimum: int,
    maximum: int,
    message: str,
    multiline: bool = False,
    collapse: bool = False,
) -> str:
    """Denetlenmiş metin; uzunluk dışındaysa `message` ile ValidationError.

    Önce denetim karakteri aranır, sonra baştaki ve sondaki boşluk atılır.
    `collapse` tek satırlı alanda aradaki boşlukları teke indirir.
    """
    text = value or ""
    if multiline:
        text = text.replace("\r\n", "\n")
    allowed = "\n" if multiline else ""
    if any(c not in allowed and unicodedata.category(c) in HIDDEN for c in text):
        raise ValidationError(MULTILINE_CONTROL_CHAR if multiline else CONTROL_CHAR)
    text = " ".join(text.split()) if collapse else text.strip()
    if not minimum <= len(text) <= maximum:
        raise ValidationError(message)
    return text
