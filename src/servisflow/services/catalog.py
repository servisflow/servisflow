"""Hazır paketler ve kontrol maddeleri (UC-12, FR-23, BR-02, BR-09, BR-25).

Paketi ve kontrol maddesini yalnız servis sahibi tanımlar. Danışman aktif
paketi iş emrine ekler: her paket kalemi ayrı bir iş emri kalemi olur ve
BR-09'a uyar (Açık'ta onaylı, sonra önerildi). Paket kalemleri iş emri
kalemleriyle aynı doğrulamadan geçer (`workorders.line_values`).
Teknisyen bulgu eklerken aktif kontrol maddesini ve hazır notu seçer; fiyat
görmez.
"""

from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from servisflow.repository.codes import ApprovalChannel, ApprovalStatus
from servisflow.repository.models import (
    CheckItem,
    LineItem,
    PackageLine,
    ServicePackage,
    WorkOrder,
)
from servisflow.services import money
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.text import clean_text
from servisflow.services.workflow import Status
from servisflow.services.workorders import (
    LINE_STATUSES,
    LINES_CLOSED,
    NOT_FOUND,
    LineInput,
    line_values,
)

PACKAGE_NOT_FOUND = "Paket bulunamadı."
CHECK_ITEM_NOT_FOUND = "Kontrol maddesi bulunamadı."
NAME_INVALID = "Ad 1–100 karakter olmalıdır."
NOTES_INVALID = "Hazır notlar toplam en çok 1000 karakter olabilir."
NO_LINES = "Pakette en az bir kalem olmalıdır."
TOO_MANY_LINES = "Pakette en çok 20 kalem olabilir."
INACTIVE_PACKAGE = "Bu paket pasif; iş emrine eklenemez."
MAX_LINES = 20


@dataclass(frozen=True)
class PackageView:
    id: int
    name: str
    active: bool
    lines: list[PackageLine]
    total_kurus: int  # KDV dahil, kalem tutarları ADR-003 fonksiyonlarıyla


@dataclass(frozen=True)
class CheckItemView:
    id: int
    name: str
    notes: list[str]
    active: bool


# --- Paketler -------------------------------------------------------------------


def _package(session: Session, package_id: int) -> ServicePackage:
    package = session.get(ServicePackage, package_id)
    if package is None:
        raise NotFoundError(PACKAGE_NOT_FOUND)
    return package


def _lines(session: Session, package_id: int) -> list[PackageLine]:
    return list(
        session.scalars(
            select(PackageLine)
            .where(PackageLine.package_id == package_id)
            .order_by(PackageLine.position)
        )
    )


def _package_view(session: Session, package: ServicePackage) -> PackageView:
    lines = _lines(session, package.id)
    total = sum(
        money.line_amounts(
            line.quantity_x100, line.unit_price_kurus, line.vat_rate
        ).total_kurus
        for line in lines
    )
    return PackageView(package.id, package.name, package.active, lines, total)


def list_packages(
    session: Session, actor: Actor, include_inactive: bool = False
) -> list[PackageView]:
    """Paketler; danışman yalnız aktifleri görür (iş emrine ekleme)."""
    require(actor, Action.MANAGE_WORK_ORDER)
    query = select(ServicePackage).order_by(ServicePackage.name, ServicePackage.id)
    if not include_inactive:
        query = query.where(ServicePackage.active.is_(True))
    return [_package_view(session, row) for row in session.scalars(query)]


def _name(value: str) -> str:
    try:
        return clean_text(value, 1, 100, NAME_INVALID, collapse=True)
    except ValidationError as error:
        raise ValidationError(str(error), field="name") from None


def _package_lines(lines: list[LineInput]) -> list[dict]:
    """Her kalem iş emri kalemiyle aynı doğrulamadan geçer; hatalı alan
    `lines.<sıra>.<alan>` olarak döner."""
    if not lines:
        raise ValidationError(NO_LINES, field="lines")
    if len(lines) > MAX_LINES:
        raise ValidationError(TOO_MANY_LINES, field="lines")
    checked = []
    for index, line in enumerate(lines):
        try:
            checked.append(line_values(line))
        except ValidationError as error:
            raise ValidationError(
                str(error), field=f"lines.{index}.{error.field}"
            ) from None
    return checked


def save_package(
    session: Session,
    clock: Clock,
    actor: Actor,
    package_id: int | None,
    name: str,
    lines: list[LineInput],
) -> ServicePackage:
    """Paket ekler ya da kalemlerini yeniden yazar (FR-23). Eklenmiş iş emri
    kalemleri kopya olduğu için değişmez (BR-25)."""
    require(actor, Action.MANAGE_SETTINGS)
    package = (
        ServicePackage(active=True)
        if package_id is None
        else _package(session, package_id)
    )
    package.name = _name(name)
    values = _package_lines(lines)
    package.updated_by_id, package.updated_at = actor.staff_id, clock.now()
    session.add(package)
    session.flush()
    session.execute(delete(PackageLine).where(PackageLine.package_id == package.id))
    session.add_all(
        PackageLine(package_id=package.id, position=index, **row)
        for index, row in enumerate(values)
    )
    session.flush()
    return package


def set_package_active(
    session: Session, clock: Clock, actor: Actor, package_id: int, active: bool
) -> ServicePackage:
    require(actor, Action.MANAGE_SETTINGS)
    package = _package(session, package_id)
    package.active = active
    package.updated_by_id, package.updated_at = actor.staff_id, clock.now()
    session.flush()
    return package


def add_package_to_work_order(
    session: Session, clock: Clock, actor: Actor, work_order_id: int, package_id: int
) -> list[LineItem]:
    """Paketin her kalemi ayrı kalem olur; Açık'ta onaylı (yüz yüze), sonra
    önerildi (BR-09, BR-25)."""
    require(actor, Action.MANAGE_WORK_ORDER)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    if work_order.status not in LINE_STATUSES:
        raise ConflictError(LINES_CLOSED)
    package = _package(session, package_id)
    if not package.active:
        raise ConflictError(INACTIVE_PACKAGE)
    approved = work_order.status == Status.OPEN
    now = clock.now()
    items = [
        LineItem(
            work_order_id=work_order_id,
            kind=line.kind,
            description=line.description,
            quantity_x100=line.quantity_x100,
            unit=line.unit,
            unit_price_kurus=line.unit_price_kurus,
            vat_rate=line.vat_rate,
            approval_status=(
                ApprovalStatus.APPROVED if approved else ApprovalStatus.PROPOSED
            ),
            approval_channel=ApprovalChannel.IN_PERSON if approved else None,
            created_by_id=actor.staff_id,
            created_at=now,
        )
        for line in _lines(session, package.id)
    ]
    session.add_all(items)
    session.flush()
    return items


# --- Kontrol maddeleri ---------------------------------------------------------------


def _notes_text(notes: list[str]) -> str | None:
    """Boş satırlar atılır; her not tek satırdır."""
    kept = [
        clean_text(note, 1, 200, NOTES_INVALID, collapse=True)
        for note in notes
        if note and not note.isspace()
    ]
    if not kept:
        return None
    text = "\n".join(kept)
    if len(text) > 1000:
        raise ValidationError(NOTES_INVALID, field="notes")
    return text


def _check_view(item: CheckItem) -> CheckItemView:
    notes = item.notes.split("\n") if item.notes else []
    return CheckItemView(item.id, item.name, notes, item.active)


def list_check_items(
    session: Session, actor: Actor, include_inactive: bool = False
) -> list[CheckItemView]:
    """Kontrol maddeleri; bulgu eklerken yalnız aktifler (FR-23)."""
    require(actor, Action.ADD_FINDING)
    query = select(CheckItem).order_by(CheckItem.position, CheckItem.id)
    if not include_inactive:
        query = query.where(CheckItem.active.is_(True))
    return [_check_view(item) for item in session.scalars(query)]


def save_check_item(
    session: Session,
    actor: Actor,
    item_id: int | None,
    name: str,
    notes: list[str],
    active: bool = True,
) -> CheckItem:
    require(actor, Action.MANAGE_SETTINGS)
    if item_id is None:
        last = session.scalar(select(func.max(CheckItem.position)))
        item = CheckItem(position=(last or 0) + 1)
    else:
        item = session.get(CheckItem, item_id)
        if item is None:
            raise NotFoundError(CHECK_ITEM_NOT_FOUND)
    item.name = _name(name)
    try:
        item.notes = _notes_text(notes)
    except ValidationError as error:
        raise ValidationError(str(error), field="notes") from None
    item.active = active
    session.add(item)
    session.flush()
    return item


def active_check_item(session: Session, item_id: int | None) -> int | None:
    """Bulguda seçilen madde aktif olmalıdır (UC-12 3a)."""
    if item_id is None:
        return None
    item = session.get(CheckItem, item_id)
    if item is None or not item.active:
        raise ValidationError(CHECK_ITEM_NOT_FOUND, field="check_item_id")
    return item.id


def check_item_name(session: Session, item_id: int | None) -> str | None:
    item = item_id and session.get(CheckItem, item_id)
    return item.name if item else None
