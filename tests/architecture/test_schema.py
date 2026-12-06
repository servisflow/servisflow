"""Veritabanında TCKN ve VKN alanı yoktur (BR-07, K6, NFR-12).

Kurulan gerçek şema SQLAlchemy `inspect` ile okunur; her tablonun her
sütun adı kimlik ve vergi numarası kalıplarıyla karşılaştırılır.
"""

import re

import pytest
from sqlalchemy import inspect

pytestmark = pytest.mark.req("BR-07")

IDENTITY = re.compile(r"tckn|tc_?kimlik|kimlik_?no|vkn|vergi|tax|national_?id", re.I)


def test_hicbir_tabloda_kimlik_ya_da_vergi_numarasi_yok(engine):
    schema = inspect(engine)
    found = [
        f"{table}.{column['name']}"
        for table in schema.get_table_names()
        for column in schema.get_columns(table)
        if IDENTITY.search(column["name"])
    ]
    assert not found, (
        "Müşteriden yalnız ad, telefon, tür ve iletişim izni alınır; TCKN ve VKN"
        f" tutulmaz (BR-07). Kaldırılacak sütunlar: {', '.join(found)}"
    )


def test_musteri_tablosu_taraniyor(engine):
    columns = {c["name"] for c in inspect(engine).get_columns("customer")}
    assert {"full_name", "phone", "kind", "contact_consent"} <= columns


@pytest.mark.parametrize("name", ["tckn", "TC_Kimlik", "vkn", "vergi_no", "tax_id"])
def test_kalip_kimlik_alan_adlarini_yakalar(name):
    assert IDENTITY.search(name)
