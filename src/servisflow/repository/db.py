"""Veritabanı bağlantısı, oturum fabrikası ve şema sürümü (ADR-002, ADR-014)."""

import os
from pathlib import Path

from sqlalchemy import Engine, create_engine, event, inspect, insert, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DB_URL_ENV = "SERVISFLOW_DB_URL"
# Proje kökü: src/servisflow/repository/db.py -> üç üst dizin
PROJECT_ROOT = Path(__file__).resolve().parents[3]
# 2: captcha_challenge, servis ayarı kısıtları (UC-01); 3: araç kısıtları (UC-02)
SCHEMA_VERSION = 3
SCHEMA_MISMATCH = (
    "Bu veritabanı dosyası ServisFlow v2 şemasına uymuyor (v1 dosyası ya da başka"
    " bir şema sürümü). Var olan dosyaya dokunulmadı. {env} ortam değişkenini yeni"
    " bir dosyaya yönlendirin, örneğin: {env}=sqlite:///servisflow-v2.db"
).format(env=DB_URL_ENV)


class Base(DeclarativeBase):
    pass


def turkish_lower(text: str | None) -> str | None:
    """Türkçe küçük harf: `I → ı`, `İ → i`, diğer harfler `str.lower()`.

    SQLite'ın `lower()` fonksiyonu yalnız ASCII harfleri çevirir; Python'un
    `lower()` fonksiyonu da `I`'yı `i`, `İ`'yi noktalı iki karakter yapar.
    Bağlantıya `tr_lower` adıyla SQL fonksiyonu olarak da kaydedilir.
    """
    if text is None:
        return None
    return text.replace("I", "ı").replace("İ", "i").lower()


class SchemaMismatchError(Exception):
    """Veritabanı bu sürümün şemasında değil; uygulama bu dosyayla açılmaz."""


def default_url() -> str:
    """Ortam değişkeni verilmemişse proje kökündeki servisflow.db.

    Uygulamanın hangi dizinden başlatıldığından bağımsızdır (PR #10 incelemesi).
    """
    return os.environ.get(DB_URL_ENV) or f"sqlite:///{PROJECT_ROOT / 'servisflow.db'}"


def make_engine(url: str | None = None) -> Engine:
    engine = create_engine(url or default_url())

    @event.listens_for(engine, "connect")
    def _prepare_connection(dbapi_connection, _record) -> None:
        # SQLite yabancı anahtarları varsayılan olarak denetlemez.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
        dbapi_connection.create_function(
            "tr_lower", 1, turkish_lower, deterministic=True
        )

    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)


def prepare_database(engine: Engine) -> None:
    """Boş veritabanında tabloları kurar; dolu veritabanının sürümünü denetler.

    Göç aracı yoktur (ADR-014): boş dosyada `create_all` ve tek `schema_version`
    satırı yazılır. Aynı sürüm varsa hiçbir şey değişmez. Tablo olup sürüm
    satırı olmayan (v1) ya da başka sürümdeki dosyada `SchemaMismatchError`.
    """
    from .models import SchemaVersion

    tables = inspect(engine).get_table_names()
    if not tables:
        with engine.begin() as connection:
            Base.metadata.create_all(connection)
            connection.execute(insert(SchemaVersion).values(version=SCHEMA_VERSION))
        return
    if SchemaVersion.__tablename__ not in tables:
        raise SchemaMismatchError(SCHEMA_MISMATCH)
    with engine.connect() as connection:
        version = connection.scalar(select(SchemaVersion.version))
    if version != SCHEMA_VERSION:
        raise SchemaMismatchError(SCHEMA_MISMATCH)
