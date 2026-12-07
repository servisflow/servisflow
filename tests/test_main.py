"""Bileşim kökü ve OpenAPI dışa aktarımı (ADR-014, ADR-017, ADR-018)."""

import json
import os
import socket
import sqlite3
import stat
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from servisflow import main, openapi
from servisflow.repository.db import DB_URL_ENV

pytestmark = pytest.mark.req("NFR-13")


def test_bos_dosyayla_uygulama_acilir(monkeypatch, tmp_path):
    path = tmp_path / "yeni.db"
    monkeypatch.setenv(DB_URL_ENV, f"sqlite:///{path}")
    monkeypatch.setenv(main.FRONTEND_DIST_ENV, str(tmp_path / "dist-yok"))
    monkeypatch.setenv(main.LINK_KEY_ENV, str(tmp_path / "link.key"))
    client = TestClient(main.create_app(), base_url="https://testserver")
    assert client.get("/api/auth/me").status_code == 401
    assert path.exists()


@pytest.mark.req("NFR-05")
def test_link_anahtari_dosyada_olusur_ve_yeniden_kullanilir(tmp_path):
    """ADR-011: anahtar veritabanının dışında durur; yeniden başlatmada aynı
    anahtar okunur, böylece danışman aynı linki yeniden görür (BR-11)."""
    path = tmp_path / "link.key"
    first = main.load_link_key(path)
    assert len(first) == main.LINK_KEY_BYTES
    assert main.load_link_key(path) == first
    path.write_bytes(b"kisa")
    with pytest.raises(ValueError):
        main.load_link_key(path)


@pytest.mark.req("NFR-05")
@pytest.mark.skipif(os.name != "posix", reason="POSIX dosya izinleri")
def test_link_anahtari_dosyasini_yalniz_sahibi_okur(tmp_path):
    """Veritabanının yanındaki dizini okuyan başka bir kullanıcı anahtarı
    okuyamaz; okusaydı her müşteri linkini tohumdan kurardı (ADR-011)."""
    path = tmp_path / "link.key"
    old = os.umask(0o022)
    try:
        main.load_link_key(path)
    finally:
        os.umask(old)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


@pytest.mark.req("NFR-05")
def test_ayni_anda_baslayan_surec_ilkinin_anahtarini_okur(tmp_path):
    """Birden çok süreçle başlatma: ilk süreç dosyayı oluşturmuş, anahtarı
    henüz yazmamış. İkinci süreç hata vermez ve yazılan anahtarı okur."""
    path = tmp_path / "link.key"
    key = b"a" * main.LINK_KEY_BYTES
    path.write_bytes(b"")
    writer = threading.Timer(0.2, path.write_bytes, args=(key,))
    writer.start()
    try:
        assert main.load_link_key(path) == key
    finally:
        writer.join()


def test_v1_dosyasiyla_turkce_hatayla_cikar(monkeypatch, tmp_path, capsys):
    path = tmp_path / "v1.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE user (id INTEGER PRIMARY KEY)")
    monkeypatch.setenv(DB_URL_ENV, f"sqlite:///{path}")
    with pytest.raises(SystemExit) as info:
        main.create_app()
    assert info.value.code == 1
    assert DB_URL_ENV in capsys.readouterr().err


def test_v1_hatasi_ansi_kod_sayfali_boruda_okunur(tmp_path):
    """Windows'ta uvicorn'un stderr'i boruya ya da dosyaya gidince cp1252 ile açılır;
    Türkçe hata kaçış dizisine dönmemeli (NFR-13)."""
    path = tmp_path / "v1.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE user (id INTEGER PRIMARY KEY)")
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONPATH=str(root / "src"), PYTHONIOENCODING="cp1252")
    env[DB_URL_ENV] = f"sqlite:///{path}"
    result = subprocess.run(
        [sys.executable, "-c", "from servisflow.main import create_app; create_app()"],
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert result.returncode == 1
    assert "şemasına uymuyor" in result.stderr.decode("utf-8")


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get(url):
    try:
        urllib.request.urlopen(url, timeout=1).read()  # nosec B310: yerel sunucu
    except urllib.error.HTTPError:
        pass


@pytest.mark.req("NFR-05")
def test_link_anahtari_erisim_gunlugunde_maskelenir(tmp_path):
    """ADR-011: anahtar adreste geçer; uvicorn'un erişim günlüğü onu yazmaz."""
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<div id='root'></div>", encoding="utf-8")
    root = Path(__file__).resolve().parents[1]
    port = _free_port()
    env = dict(os.environ, PYTHONPATH=str(root / "src"), PYTHONIOENCODING="utf-8")
    env[DB_URL_ENV] = f"sqlite:///{tmp_path / 'log.db'}"
    env[main.FRONTEND_DIST_ENV] = str(dist)
    env[main.LINK_KEY_ENV] = str(tmp_path / "link.key")
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "servisflow.main:create_app", "--factory"]
        + ["--host", "127.0.0.1", "--port", str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                _get(f"{base}/l/GIZLI-ANAHTAR-1")
                break
            except OSError:
                time.sleep(0.1)
        _get(f"{base}/api/public/links/GIZLI-ANAHTAR-2/photos/1?x=1")
    finally:
        server.terminate()
        log = server.communicate(timeout=10)[0].decode("utf-8")
    assert "GIZLI-ANAHTAR" not in log
    assert '"GET /l/*** HTTP/1.1"' in log
    assert '"GET /api/public/links/***/photos/1?x=1 HTTP/1.1"' in log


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
        "shop_name",
    }


def test_openapi_arguman_olmadan_kullanimi_soyler(capsys):
    assert openapi.main([]) == 2
    assert "python -m servisflow.openapi" in capsys.readouterr().err
