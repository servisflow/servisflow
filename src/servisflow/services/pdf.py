"""Basit metin PDF'i (ADR-020): bağımlılıksız, tek sayfa A4.

PDF'in standart Helvetica yazı tipleri kullanılır; Türkçe harfler
(ç, ğ, ı, İ, ö, ş, ü) yazı tipinin glif adlarına bir kodlama tablosuyla
(`/Differences`) bağlanır. Böylece dosyaya yazı tipi gömülmez. Metin
satırlar hâlinde konumlanır; tablo düzeni çağıranın sorumluluğundadır.
"""

from dataclasses import dataclass

# 128'den başlayan baytlar Türkçe harflerin glif adlarıdır.
_EXTRA = {
    "ç": "ccedilla",
    "Ç": "Ccedilla",
    "ğ": "gbreve",
    "Ğ": "Gbreve",
    "ı": "dotlessi",
    "İ": "Idotaccent",
    "ö": "odieresis",
    "Ö": "Odieresis",
    "ş": "scedilla",
    "Ş": "Scedilla",
    "ü": "udieresis",
    "Ü": "Udieresis",
    "•": "bullet",
    "₺": "currency",
    "·": "periodcentered",
    "–": "endash",
    "“": "quotedblleft",
    "”": "quotedblright",
}
_CODE = {char: 128 + index for index, char in enumerate(_EXTRA)}
_DIFFERENCES = "[128 " + " ".join(f"/{name}" for name in _EXTRA.values()) + "]"

PAGE_WIDTH, PAGE_HEIGHT = 595, 842  # A4, punto


@dataclass(frozen=True)
class Text:
    """Sayfadaki bir metin: sol alt köşe (punto), boyut ve kalınlık."""

    x: int
    y: int
    value: str
    size: int = 10
    bold: bool = False
    align_right: bool = False


def _encode(value: str) -> bytes:
    """Metni yazı tipinin kodlamasına çevirir; PDF dizgesi kaçışlarıyla."""
    out = bytearray()
    for char in value:
        code = _CODE.get(char, ord(char) if ord(char) < 128 else ord("?"))
        if char in "()\\":
            out += b"\\"
        out.append(code)
    return bytes(out)


def _width(value: str, size: int) -> int:
    """Helvetica için yaklaşık genişlik (harf başına yarım punto); sağa
    hizalama için yeterlidir."""
    return len(value) * size // 2


def _content(texts: list[Text]) -> bytes:
    parts = []
    for text in texts:
        x = text.x - _width(text.value, text.size) if text.align_right else text.x
        font = "F2" if text.bold else "F1"
        parts.append(
            b"BT /%s %d Tf %d %d Td (" % (font.encode(), text.size, x, text.y)
            + _encode(text.value)
            + b") Tj ET"
        )
    return b"\n".join(parts)


def _font(name: str, encoding: str) -> bytes:
    font = f"<< /Type /Font /Subtype /Type1 /BaseFont /{name}"
    return f"{font} /Encoding {encoding} >>".encode()


def render(texts: list[Text], title: str) -> bytes:
    """Tek sayfalık PDF baytları."""
    content = _content(texts)
    encoding = (
        "<< /Type /Encoding /BaseEncoding /WinAnsiEncoding"
        f" /Differences {_DIFFERENCES} >>"
    )
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}]"
            " /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>"
        ).encode(),
        _font("Helvetica", encoding),
        _font("Helvetica-Bold", encoding),
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Title (" + _encode(title) + b") /Producer (ServisFlow) >>",
    ]
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += (
        b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
        % (len(objects) + 1, len(objects), xref)
    )
    return bytes(out)
