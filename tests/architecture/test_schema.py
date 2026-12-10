"""Kimlik ve vergi numarası yalnız fatura bilgisindedir (BR-07, BR-20, NFR-17).

Kurulan gerçek şema SQLAlchemy `inspect` ile okunur; her tablonun her
sütun adı kimlik ve vergi numarası kalıplarıyla karşılaştırılır. İzin listesi
yalnız fatura bilgisini taşıyan sütunlardır: servisin kendi VKN'si ve vergi
dairesi (FR-02), fatura alıcısı tablosu ve faturanın satıcı ve alıcı kopyası
(UC-09, BR-21: gönderilen fatura değişmez, kimliği üretim anının kopyasıdır).
"""

import re

import pytest
from sqlalchemy import inspect

pytestmark = pytest.mark.req("BR-07")

IDENTITY = re.compile(r"tckn|tc_?kimlik|kimlik_?no|vkn|vergi|tax|national_?id", re.I)
INVOICE_COLUMNS = {
    "shop_settings.vkn",
    "shop_settings.tax_office",
    "billing_party.tax_id",
    "billing_party.tax_office",
    "invoice.seller_vkn",
    "invoice.seller_tax_office",
    "invoice.buyer_tax_id",
    "invoice.buyer_tax_office",
}


def _identity_columns(engine) -> set[str]:
    schema = inspect(engine)
    return {
        f"{table}.{column['name']}"
        for table in schema.get_table_names()
        for column in schema.get_columns(table)
        if IDENTITY.search(column["name"])
    }


def test_kimlik_ve_vergi_numarasi_yalniz_fatura_bilgisinde(engine):
    found = sorted(_identity_columns(engine) - INVOICE_COLUMNS)
    assert not found, (
        "Müşteriden yalnız ad, telefon, tür ve iletişim izni alınır; fatura dışında"
        " TCKN ve VKN tutulmaz (BR-07). Kimlik ve vergi numarası yalnız fatura"
        f" bilgisinde durur (BR-20). Kaldırılacak sütunlar: {', '.join(found)}"
    )


@pytest.mark.req("BR-20")
def test_izin_listesi_gercek_sutunlardir(engine):
    """Liste eskimesin: izin verilen her sütun şemada vardır."""
    assert INVOICE_COLUMNS <= _identity_columns(engine)


def test_musteri_tablosu_taraniyor(engine):
    columns = {c["name"] for c in inspect(engine).get_columns("customer")}
    assert {"full_name", "phone", "kind", "contact_consent"} <= columns


@pytest.mark.parametrize("name", ["tckn", "TC_Kimlik", "vkn", "vergi_no", "tax_id"])
def test_kalip_kimlik_alan_adlarini_yakalar(name):
    assert IDENTITY.search(name)
