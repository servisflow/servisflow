"""Servis bilgileri ve varsayılanlar yolları (UC-01; FR-02, BR-02, BR-03)."""

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel, Field, StrictInt

from servisflow.api.deps import CurrentActor, DbSession
from servisflow.services import shop

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsOut(BaseModel):
    name: str
    phone: str
    address: str
    hourly_rate_try: int
    default_vat_rate: int


class SettingsIn(BaseModel):
    name: str = Field(max_length=shop.NAME_MAX)
    phone: str = Field(max_length=20)
    address: str = Field(max_length=shop.ADDRESS_MAX)
    hourly_rate_try: Decimal
    default_vat_rate: StrictInt


def _out(settings) -> SettingsOut:
    return SettingsOut(
        name=settings.name,
        phone=settings.phone,
        address=settings.address,
        hourly_rate_try=settings.hourly_rate_kurus // 100,
        default_vat_rate=settings.default_vat_rate,
    )


@router.get("")
def get_settings(actor: CurrentActor, session: DbSession) -> SettingsOut | None:
    """Ayarlar henüz kaydedilmediyse `null`."""
    settings = shop.get_settings(session, actor)
    return None if settings is None else _out(settings)


@router.put("")
def update_settings(
    body: SettingsIn, actor: CurrentActor, session: DbSession
) -> SettingsOut:
    settings = shop.update_settings(
        session,
        actor,
        body.name,
        body.phone,
        body.address,
        body.hourly_rate_try,
        body.default_vat_rate,
    )
    return _out(settings)
