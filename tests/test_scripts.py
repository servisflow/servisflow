"""Kurulum ve demo betikleri (K1, FR-01, FR-02, ADR-014, NFR-12)."""

import io
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select

from servisflow import create_manager, demo_data
from servisflow.repository.db import DB_URL_ENV, make_engine, make_session_factory
from servisflow.repository.models import Customer, ShopSettings, Staff, Vehicle
from servisflow.services import auth

ROOT = Path(__file__).resolve().parents[1]
PAROLA = "dogru-parola-123"
ARGS = ["--full-name", "Deneme Yönetici", "--username", "yonetici"]


@pytest.fixture
def db_path(monkeypatch, tmp_path):
    path = tmp_path / "kurulum.db"
    monkeypatch.setenv(DB_URL_ENV, f"sqlite:///{path}")
    return path


def counts(path, *models):
    engine = make_engine(f"sqlite:///{path}")
    with make_session_factory(engine)() as session:
        result = [session.scalar(select(func.count()).select_from(m)) for m in models]
    engine.dispose()
    return result


def can_login(path, username, password, clock):
    engine = make_engine(f"sqlite:///{path}")
    with make_session_factory(engine)() as session:
        staff = auth.authenticate(session, clock, username, password, False)
        role = staff.role
    engine.dispose()
    return role


class Tty(io.StringIO):
    def isatty(self):
        return True


@pytest.mark.req("FR-02")
def test_borudan_parolayla_ilk_yonetici_acilir(db_path, clock, capsys):
    assert not db_path.exists()
    assert create_manager.main(ARGS, io.StringIO(f"{PAROLA}\n{PAROLA}\n")) == 0
    assert "yonetici" in capsys.readouterr().out
    assert can_login(db_path, "yonetici", PAROLA, clock) == "manager"


@pytest.mark.req("FR-02")
def test_powershell_borusunun_bom_isareti_parolaya_girmez(db_path, clock):
    """Windows PowerShell 5.1 boruya UTF-8 BOM ve CRLF ekler."""
    stdin = io.StringIO(f"﻿{PAROLA}\r\n{PAROLA}\r\n\r\n")
    assert create_manager.main(ARGS, stdin) == 0
    assert can_login(db_path, "yonetici", PAROLA, clock) == "manager"


@pytest.mark.req("FR-02")
def test_terminalde_parola_getpass_ile_sorulur(db_path, clock, monkeypatch):
    answers = iter([PAROLA, PAROLA])
    monkeypatch.setattr(create_manager.getpass, "getpass", lambda _: next(answers))
    assert create_manager.main(ARGS, Tty()) == 0
    assert can_login(db_path, "yonetici", PAROLA, clock) == "manager"


@pytest.mark.req("FR-02")
@pytest.mark.parametrize(
    "stdin_text", [f"{PAROLA}\nbaska-parola\n", "kisa\nkisa\n", ""]
)
def test_gecersiz_parolada_hesap_acilmaz(db_path, capsys, stdin_text):
    assert create_manager.main(ARGS, io.StringIO(stdin_text)) == 1
    assert capsys.readouterr().err.strip()
    if db_path.exists():
        assert counts(db_path, Staff) == [0]


@pytest.mark.req("FR-02")
def test_ikinci_kez_calisinca_reddedilir(db_path):
    assert create_manager.main(ARGS, io.StringIO(f"{PAROLA}\n{PAROLA}\n")) == 0
    other = ["--full-name", "İkinci", "--username", "ikinci"]
    assert create_manager.main(other, io.StringIO(f"{PAROLA}\n{PAROLA}\n")) == 1
    assert counts(db_path, Staff) == [1]


def _v1_file(path):
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE user (id INTEGER PRIMARY KEY)")


@pytest.mark.req("NFR-13")
@pytest.mark.parametrize(
    "run",
    [
        lambda: create_manager.main(ARGS, io.StringIO(f"{PAROLA}\n{PAROLA}\n")),
        demo_data.main,
    ],
    ids=["create_manager", "demo_data"],
)
def test_betikler_v1_dosyasina_dokunmaz(db_path, capsys, run):
    _v1_file(db_path)
    assert run() == 1
    assert DB_URL_ENV in capsys.readouterr().err


@pytest.mark.req("FR-02")
def test_betik_gercek_boruyla_calisir(tmp_path, clock):
    path = tmp_path / "boru.db"
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
    env[DB_URL_ENV] = f"sqlite:///{path}"
    result = subprocess.run(
        [sys.executable, "-m", "servisflow.create_manager", *ARGS],
        input=f"{PAROLA}\n{PAROLA}\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert can_login(path, "yonetici", PAROLA, clock) == "manager"


def _run_piped(module, path, stdin, encoding):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING=encoding)
    env[DB_URL_ENV] = f"sqlite:///{path}"
    return subprocess.run(
        [sys.executable, "-m", module, *([] if module.endswith("demo_data") else ARGS)],
        input=stdin.encode("utf-8"),
        capture_output=True,
        env=env,
        timeout=60,
    )


@pytest.mark.req("NFR-13")
@pytest.mark.parametrize(
    "module, v1_file, code, stream, expected",
    [
        ("servisflow.create_manager", False, 0, "stdout", "yonetici"),
        ("servisflow.create_manager", True, 1, "stderr", DB_URL_ENV),
        ("servisflow.demo_data", False, 0, "stdout", demo_data.DEMO_PASSWORD),
        ("servisflow.demo_data", True, 1, "stderr", DB_URL_ENV),
    ],
    ids=["yonetici", "yonetici-v1", "demo", "demo-v1"],
)
def test_betik_turkce_ciktiyi_ansi_kod_sayfali_boruya_yazar(
    tmp_path, module, v1_file, code, stream, expected
):
    """Windows'ta boru ve dosya yönlendirmesi ANSI kod sayfasıyla açılır (cp1252)."""
    path = tmp_path / "boru.db"
    if v1_file:
        _v1_file(path)
    result = _run_piped(module, path, f"{PAROLA}\n{PAROLA}\n", "cp1252")
    assert result.returncode == code, result.stderr.decode("utf-8", "replace")
    assert expected in getattr(result, stream).decode("utf-8")


@pytest.mark.req("NFR-13")
def test_ansi_kod_sayfali_borudan_turkce_parola_okunur(tmp_path, clock):
    """PowerShell boruya BOM'lu UTF-8 yazar; girdi cp1252 ile çözülmemeli."""
    path = tmp_path / "boru.db"
    parola = "güvenli-parola-2026"
    stdin = f"﻿{parola}\r\n{parola}\r\n"
    result = _run_piped("servisflow.create_manager", path, stdin, "cp1252")
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    assert can_login(path, "yonetici", parola, clock) == "manager"


@pytest.mark.req("NFR-12")
def test_demo_verisi_yuklenir_ve_demo_parolasiyla_girilir(db_path, clock, capsys):
    assert demo_data.main() == 0
    assert demo_data.DEMO_PASSWORD in capsys.readouterr().out
    assert counts(db_path, Staff, ShopSettings, Customer, Vehicle) == [4, 1, 2, 2]
    for username, role in [("yonetici", "manager"), ("murat", "advisor")]:
        assert can_login(db_path, username, demo_data.DEMO_PASSWORD, clock) == role
    assert can_login(db_path, "hasan", demo_data.DEMO_PASSWORD, clock) == "technician"


@pytest.mark.req("NFR-12")
def test_demo_verisi_ikinci_kez_hicbir_seyi_degistirmez(db_path, capsys):
    assert demo_data.main() == 0
    before = counts(db_path, Staff, ShopSettings, Customer, Vehicle)
    capsys.readouterr()
    assert demo_data.main() == 0
    assert "zaten" in capsys.readouterr().out
    assert counts(db_path, Staff, ShopSettings, Customer, Vehicle) == before


@pytest.mark.req("NFR-12")
def test_yonetici_varken_demo_verisi_yazilmaz(db_path):
    assert create_manager.main(ARGS, io.StringIO(f"{PAROLA}\n{PAROLA}\n")) == 0
    assert demo_data.main() == 0
    assert counts(db_path, Staff, Customer) == [1, 0]
