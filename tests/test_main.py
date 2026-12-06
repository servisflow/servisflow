"""Bileşim kökü ve OpenAPI dışa aktarımı (ADR-014, ADR-017, ADR-018)."""

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from servisflow import main, openapi
from servisflow.repository.db import DB_URL_ENV

pytestmark = pytest.mark.req("NFR-13")


def test_bos_dosyayla_uygulama_acilir(monkeypatch, tmp_path):
    path = tmp_path / "yeni.db"
    monkeypatch.setenv(DB_URL_ENV, f"sqlite:///{path}")
    monkeypatch.setenv(main.FRONTEND_DIST_ENV, str(tmp_path / "dist-yok"))
    client = TestClient(main.create_app(), base_url="https://testserver")
    assert client.get("/api/auth/me").status_code == 401
    assert path.exists()


def test_v1_dosyasiyla_turkce_hatayla_cikar(monkeypatch, tmp_path, capsys):
    path = tmp_path / "v1.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE user (id INTEGER PRIMARY KEY)")
    monkeypatch.setenv(DB_URL_ENV, f"sqlite:///{path}")
    with pytest.raises(SystemExit) as info:
        main.create_app()
    assert info.value.code == 1
    assert DB_URL_ENV in capsys.readouterr().err


def test_openapi_belgesi_yazilir(tmp_path):
    out = tmp_path / "openapi.json"
    assert openapi.main([str(out)]) == 0
    schema = json.loads(out.read_text(encoding="utf-8"))
    assert {"/api/auth/login", "/api/auth/logout", "/api/auth/me"} <= set(
        schema["paths"]
    )
    me = schema["components"]["schemas"]["MeOut"]["properties"]
    assert set(me) == {
        "id",
        "full_name",
        "username",
        "role",
        "must_change_password",
        "permissions",
    }


def test_openapi_arguman_olmadan_kullanimi_soyler(capsys):
    assert openapi.main([]) == 2
    assert "python -m servisflow.openapi" in capsys.readouterr().err
