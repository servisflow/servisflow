"""Veritabanı adresi, şema kurulumu ve sürüm denetimi (ADR-014, NFR-13)."""

import sqlite3

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from servisflow.repository import db
from servisflow.repository.models import OdometerReading, SchemaVersion

pytestmark = pytest.mark.req("NFR-13")


def test_varsayilan_veritabani_proje_kokunde(monkeypatch, tmp_path):
    monkeypatch.delenv(db.DB_URL_ENV, raising=False)
    monkeypatch.chdir(tmp_path)
    assert db.default_url() == f"sqlite:///{db.PROJECT_ROOT / 'servisflow.db'}"
    assert (db.PROJECT_ROOT / "pyproject.toml").exists()


def test_ortam_degiskeni_veritabani_adresini_degistirir(monkeypatch):
    monkeypatch.setenv(db.DB_URL_ENV, "sqlite://")
    assert db.default_url() == "sqlite://"
    db.make_engine().dispose()


def _engine(path):
    return db.make_engine(f"sqlite:///{path}")


def _version_rows(engine):
    with engine.connect() as connection:
        return connection.execute(select(SchemaVersion.version)).scalars().all()


def test_bos_dosyada_tablolar_ve_tek_surum_satiri_kurulur(tmp_path):
    engine = _engine(tmp_path / "yeni.db")
    db.prepare_database(engine)
    assert {"staff", "work_order", "schema_version"} <= set(
        inspect(engine).get_table_names()
    )
    assert _version_rows(engine) == [db.SCHEMA_VERSION]
    engine.dispose()


def test_ayni_surumde_ikinci_acilis_hicbir_sey_degistirmez(tmp_path):
    engine = _engine(tmp_path / "yeni.db")
    db.prepare_database(engine)
    db.prepare_database(engine)
    assert _version_rows(engine) == [db.SCHEMA_VERSION]
    engine.dispose()


def test_v1_dosyasi_anlasilir_hatayla_reddedilir(tmp_path):
    path = tmp_path / "v1.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE user (id INTEGER PRIMARY KEY)")
    engine = _engine(path)
    with pytest.raises(db.SchemaMismatchError) as info:
        db.prepare_database(engine)
    assert db.DB_URL_ENV in str(info.value)
    assert inspect(engine).get_table_names() == ["user"]
    engine.dispose()


def test_baska_surumdeki_dosya_reddedilir(tmp_path):
    engine = _engine(tmp_path / "eski.db")
    db.prepare_database(engine)
    with engine.begin() as connection:
        connection.execute(SchemaVersion.__table__.update().values(version=99))
    with pytest.raises(db.SchemaMismatchError):
        db.prepare_database(engine)
    engine.dispose()


def test_yabanci_anahtarlar_denetlenir(session, clock):
    session.add(
        OdometerReading(vehicle_id=999, km=10, source="intake", read_at=clock.now())
    )
    with pytest.raises(IntegrityError):
        session.flush()
