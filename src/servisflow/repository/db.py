"""Veritabanı bağlantısı, oturum fabrikası ve şema sürümü (ADR-002, ADR-014)."""

import os
import unicodedata
from pathlib import Path

from sqlalchemy import Engine, create_engine, event, inspect, insert, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DB_URL_ENV = "SERVISFLOW_DB_URL"
# Proje kökü: src/servisflow/repository/db.py -> üç üst dizin
PROJECT_ROOT = Path(__file__).resolve().parents[3]
# 2: captcha_challenge, servis ayarı kısıtları (UC-01); 3: araç kısıtları (UC-02);
# 4: iş emrinde araç ve araç başına tek açık iş emri, kabul kısıtları (UC-03);
# 5: kalemde işçilik süresi, açıklama ve birim uzunluğu, onaylı kalemin fiyatı (UC-04);
# 6: servis ayarında il ve ilçe, fatura bilgileri, teslim sözü, son kaydeden;
#    personelde uzmanlık (UC-01, K9);
# 7: link anahtarının özeti ve tohumu, açılma zamanları; imza tablosu ve
#    değişmezlik tetikleyicileri; onay kaydında imza ve ad kısıtı (UC-06);
# 8: servis fişinde teslim alanın imzası, kapatan personel, sonraki bakım km ve
#    tarihi; fişin değişmezlik tetikleyicileri (UC-07)
SCHEMA_VERSION = 14
SCHEMA_MISMATCH = (
    "Bu veritabanı dosyası ServisFlow v2 şemasına uymuyor (v1 dosyası ya da başka"
    " bir şema sürümü). Var olan dosyaya dokunulmadı. {env} ortam değişkenini yeni"
    " bir dosyaya yönlendirin, örneğin: {env}=sqlite:///servisflow-v2.db"
).format(env=DB_URL_ENV)


class Base(DeclarativeBase):
    pass


def search_fold(text: str | None) -> str | None:
    """Aramada karşılaştırılan biçim: küçük harf, Türkçe harfler Latin karşılığı.

    `İ`, `I`, `ı` ve `i` aynı harf olur; `ş → s`, `ğ → g`, `ü → u`, `ö → o`,
    `ç → c` (aksan işareti atılır). Kullanıcı adı Türkçe harfle ya da harfsiz
    yazabilir: "ISMAIL" "İsmail"i, "kilic" "Kılıç"ı bulur. SQLite'ın `lower()`
    fonksiyonu yalnız ASCII harfleri çevirdiği için bağlantıya `search_fold`
    adıyla SQL fonksiyonu olarak da kaydedilir.
    """
    if text is None:
        return None
    decomposed = unicodedata.normalize("NFKD", text.replace("ı", "i"))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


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
            "search_fold", 1, search_fold, deterministic=True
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
