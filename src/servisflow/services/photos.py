"""Fotoğraf temizleme ve okuma (ADR-012, NFR-12, YN-05).

Yüklenen dosyanın türü içerikten denetlenir; uzantıya bakılmaz. Pillow yalnız
JPEG ve PNG çözücüsüyle açar. Fotoğraf EXIF yönüne göre döndürülür, en uzun
kenarı 2048 piksele küçültülür ve hiç meta veri olmadan (konum dahil) JPEG
olarak yeniden kodlanır.
"""

import io
from typing import BinaryIO

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from servisflow.repository.models import (
    CLOSED_STATUSES,
    PHOTO_MAX_BYTES,
    ApprovalLink,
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
LINK_NOT_FOUND = "Bu bağlantı geçerli değil."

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


def photo_bytes_for_link(session: Session, token: str, photo_id: int) -> bytes:
    """Müşteri linkinden fotoğraf (ADR-011).

    Bilinmeyen anahtar, kapanmış iş emrinin linki ve başka iş emrinin
    fotoğrafı aynı mesajı alır; hangisi olduğu sızmaz (NFR-05).
    """
    link = session.scalar(select(ApprovalLink).where(ApprovalLink.token == token))
    photo = session.get(Photo, photo_id)
    if link is None or photo is None:
        raise NotFoundError(LINK_NOT_FOUND)
    work_order = session.get(WorkOrder, link.work_order_id)
    if (
        work_order.status in CLOSED_STATUSES
        or _work_order_id(session, photo) != work_order.id
    ):
        raise NotFoundError(LINK_NOT_FOUND)
    return photo.data
