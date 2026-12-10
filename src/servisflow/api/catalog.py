"""Hazır paket ve kontrol maddesi yolları (UC-12, FR-23, BR-25).

Paket yolları masa yoludur (`require_desk`): teknisyen paket fiyatı görmez.
Kontrol maddesi listesi teknisyene de açıktır (bulgu formu). Tanımları
değiştirmeyi servis katmanı yalnız servis sahibine açar.
"""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StrictBool

from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    require_desk,
)
from servisflow.api.workorders import (
    TEXT_LIMIT,
    LineIn,
    WorkOrderOut,
    work_order_detail,
)
from servisflow.services import catalog
from servisflow.services.workorders import LineKind

packages = APIRouter(tags=["catalog"], dependencies=[Depends(require_desk)])
check_items = APIRouter(prefix="/api/check-items", tags=["catalog"])


class PackageIn(BaseModel):
    name: str = Field(max_length=TEXT_LIMIT)
    lines: list[LineIn] = Field(max_length=catalog.MAX_LINES + 5)


class ActiveIn(BaseModel):
    active: StrictBool


class PackageLineOut(BaseModel):
    kind: LineKind
    description: str
    quantity: Decimal
    unit: str
    unit_price_try: Decimal
    vat_rate: int


class PackageOut(BaseModel):
    id: int
    name: str
    active: bool
    total_kurus: int
    lines: list[PackageLineOut]


class AddPackageIn(BaseModel):
    package_id: RecordId


class CheckItemIn(BaseModel):
    name: str = Field(max_length=TEXT_LIMIT)
    notes: list[str] = Field(default_factory=list, max_length=20)
    active: StrictBool = True


class CheckItemOut(BaseModel):
    id: int
    name: str
    notes: list[str]
    active: bool


def _package(view: catalog.PackageView) -> PackageOut:
    return PackageOut(
        id=view.id,
        name=view.name,
        active=view.active,
        total_kurus=view.total_kurus,
        lines=[
            PackageLineOut(
                kind=LineKind(line.kind),
                description=line.description,
                quantity=Decimal(line.quantity_x100) / 100,
                unit=line.unit,
                unit_price_try=Decimal(line.unit_price_kurus) / 100,
                vat_rate=line.vat_rate,
            )
            for line in view.lines
        ],
    )


def _find(session, actor, package_id: int) -> PackageOut:
    views = catalog.list_packages(session, actor, include_inactive=True)
    return _package(next(view for view in views if view.id == package_id))


@packages.get("/api/packages")
def list_packages(
    session: DbSession, actor: CurrentActor, all: bool = False
) -> list[PackageOut]:
    return [_package(v) for v in catalog.list_packages(session, actor, all)]


@packages.post("/api/packages", status_code=201)
def create_package(
    body: PackageIn, session: DbSession, clock: ClockDep, actor: CurrentActor
) -> PackageOut:
    lines = [line.to_input() for line in body.lines]
    package = catalog.save_package(session, clock, actor, None, body.name, lines)
    return _find(session, actor, package.id)


@packages.put("/api/packages/{package_id}")
def update_package(
    package_id: RecordId,
    body: PackageIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> PackageOut:
    lines = [line.to_input() for line in body.lines]
    catalog.save_package(session, clock, actor, package_id, body.name, lines)
    return _find(session, actor, package_id)


@packages.put("/api/packages/{package_id}/active")
def set_package_active(
    package_id: RecordId,
    body: ActiveIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> PackageOut:
    catalog.set_package_active(session, clock, actor, package_id, body.active)
    return _find(session, actor, package_id)


@packages.post("/api/work-orders/{work_order_id}/packages")
def add_package(
    work_order_id: RecordId,
    body: AddPackageIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> WorkOrderOut:
    catalog.add_package_to_work_order(
        session, clock, actor, work_order_id, body.package_id
    )
    return work_order_detail(session, clock, actor, work_order_id)


@check_items.get("")
def list_check_items(
    session: DbSession, actor: CurrentActor, all: bool = False
) -> list[CheckItemOut]:
    return [
        CheckItemOut(**vars(view))
        for view in catalog.list_check_items(session, actor, all)
    ]


def _check_out(session, actor, item_id: int) -> CheckItemOut:
    views = catalog.list_check_items(session, actor, include_inactive=True)
    return CheckItemOut(**vars(next(v for v in views if v.id == item_id)))


@check_items.post("", status_code=201)
def create_check_item(
    body: CheckItemIn, session: DbSession, actor: CurrentActor
) -> CheckItemOut:
    item = catalog.save_check_item(
        session, actor, None, body.name, body.notes, body.active
    )
    return _check_out(session, actor, item.id)


@check_items.put("/{item_id}")
def update_check_item(
    item_id: RecordId, body: CheckItemIn, session: DbSession, actor: CurrentActor
) -> CheckItemOut:
    catalog.save_check_item(session, actor, item_id, body.name, body.notes, body.active)
    return _check_out(session, actor, item_id)
