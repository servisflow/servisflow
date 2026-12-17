"""Bulgu kaydı (UC-05; FR-10, BR-13, KT-2; ADR-012).

Teknisyen yalnız kendisine atanmış iş emrinde, yönetici ve danışman her iş
emrinde bulgu ekler (rol ve yetki matrisi). Bulgu Teşhis ve İşlemde
durumlarında eklenir. Renk zorunludur; sarı ve kırmızı bulguda not ve en az
bir fotoğraf zorunludur (KT-2). Yetki, durum, renk, not ve fotoğraf sayısı
denetlenmeden fotoğraflar okunmaz; sonra her fotoğrafın türü içerikten
denetlenir ve meta verisi atılır (`photos.sanitize_image`).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import BinaryIO

from sqlalchemy import select
from sqlalchemy.orm import Session

from servisflow.repository.codes import FindingColor, PhotoAngle
from servisflow.repository.models import CheckItem, Finding, Photo, Staff, WorkOrder
from servisflow.services.access import Action, Actor, require, require_assigned
from servisflow.services.clock import Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.photos import sanitize_image
from servisflow.services.text import clean_text
from servisflow.services.workflow import Status

# Bulgu ve bulguya bağlı kalem önerisi bu durumlarda eklenir. Atama iş emrini
# Açık'tan çıkarır; Onay bekliyor'da müşteri kalemleri görür (BR-10).
FINDING_STATUSES = (Status.DIAGNOSIS, Status.IN_PROGRESS)
# KT-2: bu renklerde not ve en az bir fotoğraf zorunludur (BR-13).
NEEDS_EVIDENCE = frozenset({FindingColor.SOON, FindingColor.URGENT})
NOTE_MAX = 500  # YN-06
MAX_PHOTOS = 5  # YN-05

NOT_FOUND = "İş emri bulunamadı."
FINDINGS_CLOSED = "Bulgu yalnız Teşhis ve İşlemde durumundaki iş emrine eklenir."
COLOR_INVALID = "Bulgunun rengini seçin: yeşil, sarı ya da kırmızı."
NOTE_INVALID = f"Not en fazla {NOTE_MAX} karakter olabilir."
NOTE_REQUIRED = (
    f"Sarı ve kırmızı bulguda not zorunludur (en fazla {NOTE_MAX} karakter)."
)
PHOTO_REQUIRED = "Sarı ve kırmızı bulguda en az bir fotoğraf zorunludur."
TOO_MANY_PHOTOS = f"Bir bulguya en fazla {MAX_PHOTOS} fotoğraf eklenir."


@dataclass(frozen=True)
class FindingView:
    id: int
    color: FindingColor
    note: str | None
    staff_name: str
    created_at: datetime
    photo_ids: list[int]
    check_item_name: str | None = None


def _for_field(field: str, parse, *args):
    """Hatayı isteğin alanına bağlar; ön yüz mesajı o alanın altında gösterir."""
    try:
        return parse(*args)
    except ValidationError as exc:
        raise ValidationError(str(exc), field=field) from exc


def _color(value: str | None) -> FindingColor:
    if value not in tuple(FindingColor):
        raise ValidationError(COLOR_INVALID, field="color")
    return FindingColor(value)


def _note(color: FindingColor, note: str | None) -> str | None:
    """Sarı ve kırmızıda zorunlu, yeşilde isteğe bağlı not (KT-2).

    Uzun not her renkte uzunluk mesajını alır; boş not saklanmaz.
    """
    text = _for_field("note", clean_text, note, 0, NOTE_MAX, NOTE_INVALID, True)
    if not text and color in NEEDS_EVIDENCE:
        raise ValidationError(NOTE_REQUIRED, field="note")
    return text or None


def _check_photo_count(color: FindingColor, photos: list) -> None:
    if color in NEEDS_EVIDENCE and not photos:
        raise ValidationError(PHOTO_REQUIRED, field="photos")
    if len(photos) > MAX_PHOTOS:
        raise ValidationError(TOO_MANY_PHOTOS, field="photos")


def add_finding(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    color: str | None,
    note: str | None,
    photos: list[bytes | BinaryIO],
    check_item_id: int | None = None,
) -> Finding:
    """Bulguyu ve fotoğraflarını tek işlemde kaydeder (FR-10, KT-2).

    Seçilen kontrol maddesi aktif olmalıdır (FR-23, UC-12 3a).

    Alanlar formdaki sırayla denetlenir (renk, not, fotoğraflar); ilk hatalı
    alan `field` ile döner. Fotoğraf akışları en son okunur.
    """
    require(actor, Action.ADD_FINDING)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    require_assigned(actor, work_order.technician_id)
    if work_order.status not in FINDING_STATUSES:
        raise ConflictError(FINDINGS_CLOSED)
    checked_color = _color(color)
    checked_item = _check_item(session, check_item_id)
    checked_note = _note(checked_color, note)
    _check_photo_count(checked_color, photos)
    clean = [_for_field("photos", sanitize_image, photo) for photo in photos]
    now = clock.now()
    finding = Finding(
        work_order_id=work_order_id,
        technician_id=actor.staff_id,
        color=checked_color,
        note=checked_note,
        check_item_id=checked_item,
        created_at=now,
    )
    session.add(finding)
    session.flush()
    session.add_all(
        Photo(
            finding_id=finding.id,
            angle=PhotoAngle.FINDING,
            data=data,
            size_bytes=len(data),
            created_at=now,
        )
        for data in clean
    )
    session.flush()
    return finding


CHECK_ITEM_INVALID = "Kontrol maddesi bulunamadı ya da pasif."


def _check_item(session: Session, item_id: int | None) -> int | None:
    if item_id is None:
        return None
    item = session.get(CheckItem, item_id)
    if item is None or not item.active:
        raise ValidationError(CHECK_ITEM_INVALID, field="check_item_id")
    return item.id


def finding_views(session: Session, work_order_id: int) -> list[FindingView]:
    """İş emrinin bulguları kayıt sırasıyla; fotoğraf kimlikleri ve kaydedenle.

    Yetkiyi çağıran görünüm denetler.
    """
    rows = session.execute(
        select(Finding, Staff.full_name)
        .join(Staff, Staff.id == Finding.technician_id)
        .where(Finding.work_order_id == work_order_id)
        .order_by(Finding.created_at, Finding.id)
    ).all()
    photo_ids: dict[int, list[int]] = {finding.id: [] for finding, _ in rows}
    for photo_id, finding_id in session.execute(
        select(Photo.id, Photo.finding_id)
        .where(Photo.finding_id.in_(photo_ids))
        .order_by(Photo.id)
    ):
        photo_ids[finding_id].append(photo_id)
    used = {finding.check_item_id for finding, _ in rows} - {None}
    names = {
        item.id: item.name
        for item in session.scalars(select(CheckItem).where(CheckItem.id.in_(used)))
    }
    return [
        FindingView(
            id=finding.id,
            color=FindingColor(finding.color),
            note=finding.note,
            staff_name=name,
            created_at=finding.created_at,
            photo_ids=photo_ids[finding.id],
            check_item_name=names.get(finding.check_item_id),
        )
        for finding, name in rows
    ]
