"""Servis bilgileri, fatura bilgileri ve varsayılanlar yolları (UC-01; FR-02,
BR-02, BR-03, BR-20, BR-28, BR-29)."""

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel, Field, StrictInt

from servisflow.api.deps import ClockDep, CurrentActor, DbSession
from servisflow.services import shop
from servisflow.services.shop import PromiseDefault

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsOut(BaseModel):
    name: str
    phone: str
    address: str
    hourly_rate_try: int
    default_vat_rate: int
    city_district: str | None
    legal_name: str | None
    tax_office: str | None
    # VKN yanıtta yalnız maskeli gider (BR-20, NFR-17).
    vkn_masked: str | None
    invoice_prefix: str | None
    promise_default: PromiseDefault
    updated_by_name: str | None
    updated_at: datetime | None
    next_work_order_number: str


class SettingsIn(BaseModel):
    name: str = Field(max_length=shop.NAME_MAX)
    phone: str = Field(max_length=20)
    address: str = Field(max_length=shop.ADDRESS_MAX)
    hourly_rate_try: Decimal
    default_vat_rate: StrictInt
    city_district: str | None = Field(default=None, max_length=shop.CITY_MAX)
    legal_name: str | None = Field(default=None, max_length=shop.LEGAL_NAME_MAX)
    tax_office: str | None = Field(default=None, max_length=shop.TAX_OFFICE_MAX)
    # null: kayıtlı VKN değişmez; boş metin: VKN silinir.
    vkn: str | None = Field(default=None, max_length=20)
    invoice_prefix: str | None = Field(default=None, max_length=10)
    promise_default: str = Field(default="none", max_length=20)


def _out(view: shop.SettingsView) -> SettingsOut | None:
    settings = view.settings
    if settings is None:
        return None
    return SettingsOut(
        name=settings.name,
        phone=settings.phone,
        address=settings.address,
        hourly_rate_try=settings.hourly_rate_kurus // 100,
        default_vat_rate=settings.default_vat_rate,
        city_district=settings.city_district,
        legal_name=settings.legal_name,
        tax_office=settings.tax_office,
        vkn_masked=None if settings.vkn is None else shop.mask_vkn(settings.vkn),
        invoice_prefix=settings.invoice_prefix,
        promise_default=PromiseDefault(settings.promise_default),
        updated_by_name=view.updated_by_name,
        updated_at=settings.updated_at,
        next_work_order_number=view.next_work_order_number,
    )


@router.get("")
def get_settings(
    actor: CurrentActor, session: DbSession, clock: ClockDep
) -> SettingsOut | None:
    """Ayarlar henüz kaydedilmediyse `null`."""
    return _out(shop.settings_view(session, clock, actor))


@router.put("")
def update_settings(
    body: SettingsIn, actor: CurrentActor, session: DbSession, clock: ClockDep
) -> SettingsOut:
    shop.update_settings(session, clock, actor, **body.model_dump())
    # Kayıt az önce yazıldı; görünüm hiçbir zaman boş değildir.
    return _out(shop.settings_view(session, clock, actor))  # type: ignore[return-value]
