"""Fotoğraf ve imza temizleme, personel için fotoğraf okuma (ADR-012, ADR-021).

Yüklenen dosyanın türü içerikten denetlenir; uzantıya bakılmaz. Pillow yalnız
JPEG ve PNG çözücüsüyle açar. Fotoğraf EXIF yönüne göre döndürülür, en uzun
kenarı 2048 piksele küçültülür ve hiç meta veri olmadan (konum dahil) JPEG
olarak yeniden kodlanır. İmza yalnız PNG olur, boyutu sınırlıdır ve meta
verisiz PNG olarak yeniden kodlanır (NFR-12). Müşteri linkinden fotoğraf
okuma `services.approvals`'tadır.
"""

import io
from typing import BinaryIO

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from servisflow.repository.models import (
    PHOTO_MAX_BYTES,
    SIGNATURE_MAX_BYTES,
    Finding,
    Photo,
    WorkOrder,
)
from servisflow.services.access import Action, Actor, require, require_assigned
from servisflow.services.errors import NotFoundError, ValidationError

MAX_UPLOAD_BYTES = PHOTO_MAX_BYTES
MAX_EDGE = 2048
JPEG_QUALITY = 85
TOO_LARGE = "Fotoğraf en fazla 10 MB olabilir."
NOT_AN_IMAGE = "Dosya bir JPEG ya da PNG fotoğraf değil."
PHOTO_NOT_FOUND = "Fotoğraf bulunamadı."
SIGNATURE_MAX_WIDTH = 1200
SIGNATURE_MAX_HEIGHT = 400
SIGNATURE_INVALID = (
    "İmza okunamadı. İmzanızı yeniden çizin"
    f" (PNG, en fazla {SIGNATURE_MAX_WIDTH} × {SIGNATURE_MAX_HEIGHT} piksel,"
    f" {SIGNATURE_MAX_BYTES // 1024} KB)."
)
SIGNATURE_EMPTY = "İmza alanı boş. İmzanızı çizin."
# Görünür mürekkep: beyaz zemine konunca koyu (parlaklık < 128) olan piksel.
# 4 piksellik kalemle ~25 piksellik bir çizgi; tek dokunuşun noktası ~20 pikseldir.
INK_MIN_PIXELS = 100
INK_DARK_BELOW = 128

_DECODE_ERRORS = (
    UnidentifiedImageError,
    Image.DecompressionBombError,
    OSError,
    SyntaxError,
    ValueError,
    EOFError,
)


def sanitize_image(data: bytes | BinaryIO) -> bytes:
    """Fotoğrafı doğrular ve meta verisiz, küçültülmüş JPEG olarak döndürür.

    Yüklenen dosyanın akışı verilirse sınırın 1 bayt fazlası okunur; dosya
    belleğe bütün alınmaz, fazlası varsa reddedilir.
    """
    if not isinstance(data, bytes):
        data = data.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValidationError(TOO_LARGE)
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG"]) as image:
            if image.width * image.height > Image.MAX_IMAGE_PIXELS:
                raise ValidationError(NOT_AN_IMAGE)
            upright = ImageOps.exif_transpose(image).convert("RGB")
    except _DECODE_ERRORS as exc:
        raise ValidationError(NOT_AN_IMAGE) from exc
    upright.thumbnail((MAX_EDGE, MAX_EDGE))
    # Pillow kaynaktan okuduğu bilgiyi (ör. JPEG yorumu) kayıtta yeniden yazar;
    # yalnız pikseller kalsın diye bu bilgi atılır.
    upright.info = {}
    out = io.BytesIO()
    upright.save(out, format="JPEG", quality=JPEG_QUALITY)
    return out.getvalue()


def sanitize_signature(data: bytes) -> bytes:
    """İmzayı doğrular ve meta verisiz PNG olarak döndürür (ADR-021).

    Yalnız PNG kabul edilir; dosya en çok 200 KB, görüntü en çok 1200 × 400
    pikseldir. Görünür mürekkebi `INK_MIN_PIXELS`'ten az olan imza boştur
    (UC-06 6b): saydam, soluk ya da tek dokunuşluk PNG imza değildir. Saydamlık
    korunur; PNG metin parçaları, renk profili ve diğer bilgiler atılır.
    """
    if not 0 < len(data) <= SIGNATURE_MAX_BYTES:
        raise ValidationError(SIGNATURE_INVALID)
    try:
        with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
            if image.width > SIGNATURE_MAX_WIDTH or image.height > SIGNATURE_MAX_HEIGHT:
                raise ValidationError(SIGNATURE_INVALID)
            pixels = image.convert("RGBA")
    except _DECODE_ERRORS as exc:
        raise ValidationError(SIGNATURE_INVALID) from exc
    if _ink_pixels(pixels) < INK_MIN_PIXELS:
        raise ValidationError(SIGNATURE_EMPTY)
    pixels.info = {}
    out = io.BytesIO()
    pixels.save(out, format="PNG", optimize=True)
    clean = out.getvalue()
    # Yeniden kodlanan dosya nadiren girdiden büyük olur; sınır saklanana da uyar.
    if len(clean) > SIGNATURE_MAX_BYTES:
        raise ValidationError(SIGNATURE_INVALID)
    return clean


def _ink_pixels(pixels: Image.Image) -> int:
    """Beyaz kâğıda basılınca koyu görünen piksel sayısı."""
    paper = Image.new("RGBA", pixels.size, (255, 255, 255, 255))
    gray = Image.alpha_composite(paper, pixels).convert("L")
    return sum(gray.histogram()[:INK_DARK_BELOW])


def _work_order_id(session: Session, photo: Photo) -> int | None:
    if photo.intake_id is not None:
        query = select(WorkOrder.id).where(WorkOrder.intake_id == photo.intake_id)
    else:
        query = select(Finding.work_order_id).where(Finding.id == photo.finding_id)
    return session.scalar(query)


def photo_bytes(session: Session, actor: Actor, photo_id: int) -> bytes:
    """Personel için fotoğraf; teknisyen yalnız kendi iş emrininkini görür."""
    require(actor, Action.VIEW_WORK_ORDER)
    photo = session.get(Photo, photo_id)
    work_order_id = photo and _work_order_id(session, photo)
    if work_order_id is None:
        raise NotFoundError(PHOTO_NOT_FOUND)
    work_order = session.get(WorkOrder, work_order_id)
    require_assigned(actor, work_order.technician_id)
    return photo.data
