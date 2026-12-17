"""Bileşim kökü: ortamdan ayarları okur ve katmanları bağlar (ADR-001, ADR-017).

Çalıştırma: uvicorn servisflow.main:create_app --factory
Ortam: SERVISFLOW_DB_URL (veritabanı), SERVISFLOW_FRONTEND_DIST (ön yüz
derlemesi; varsayılan <proje kökü>/frontend/dist), SERVISFLOW_LINK_KEY_FILE
(müşteri linki anahtarlarını türeten gizli anahtarın dosyası; varsayılan
<proje kökü>/servisflow-link.key, yoksa oluşturulur).
"""

import logging
import os
import re
import secrets
import sys
import time
from pathlib import Path

from fastapi import FastAPI

from servisflow.api.app import build_app
from servisflow.cli import utf8_output
from servisflow.repository.db import (
    PROJECT_ROOT,
    SchemaMismatchError,
    make_engine,
    make_session_factory,
    prepare_database,
)
from servisflow.services.clock import SystemClock

FRONTEND_DIST_ENV = "SERVISFLOW_FRONTEND_DIST"
LINK_KEY_ENV = "SERVISFLOW_LINK_KEY_FILE"
LINK_KEY_BYTES = 32
LINK_KEY_WAIT_STEPS = 20  # yarım dosyada en çok 1 saniye beklenir
LINK_KEY_WAIT_SECONDS = 0.05
_LINK_TOKEN = re.compile(r"^(/l/|/api/public/links/)[^/?#]+")


class _MaskLinkTokens(logging.Filter):
    """Erişim günlüğünde link anahtarını `***` yapar (ADR-011, NFR-05).

    uvicorn kaydı `(istemci, yöntem, yol, sürüm, durum)` argümanlarıyla yazar.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
            path = _LINK_TOKEN.sub(r"\1***", args[2])
            record.args = (*args[:2], path, *args[3:])
        return True


_MASK_LINK_TOKENS = _MaskLinkTokens()


def load_link_key(path: Path) -> bytes:
    """Müşteri linki anahtarlarının gizli anahtarı (ADR-011 güncellemesi).

    Dosya yoksa 32 rastgele baytla, yalnız sahibinin okuyabileceği izinle
    (POSIX'te 0600) oluşturulur; varsa okunur. Oluşturma tek adımdır
    (`O_CREAT | O_EXCL`): aynı anda başlayan ikinci süreç dosyayı bulur ve
    ilkinin yazdığı anahtarı okur. Anahtar veritabanının dışında durur:
    veritabanını okuyan kişi linki kuramaz. Dosya silinirse danışmanın sonraki
    "Onay iste"si ya da "Linki göster"i linki yeniler.
    """
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except FileExistsError:
        return _read_link_key(path)
    with os.fdopen(descriptor, "wb") as file:
        file.write(secrets.token_bytes(LINK_KEY_BYTES))
    return _read_link_key(path)


def _read_link_key(path: Path) -> bytes:
    """Dosyayı oluşturan süreç anahtarı henüz yazmamış olabilir; kısa bir süre
    beklenir. Süre sonunda da kısaysa dosya bozuktur."""
    for _ in range(LINK_KEY_WAIT_STEPS):
        key = path.read_bytes()
        if len(key) >= LINK_KEY_BYTES:
            return key
        time.sleep(LINK_KEY_WAIT_SECONDS)
    raise ValueError(f"{path}: link anahtarı en az {LINK_KEY_BYTES} bayt olmalı")


def create_app() -> FastAPI:
    # Aynı nesne ikinci kez eklenmez; fabrika tekrar çağrılsa da filtre tektir.
    logging.getLogger("uvicorn.access").addFilter(_MASK_LINK_TOKENS)
    engine = make_engine()
    try:
        prepare_database(engine)
    except SchemaMismatchError as exc:
        engine.dispose()
        utf8_output()
        print(exc, file=sys.stderr)
        raise SystemExit(1) from exc
    dist = os.environ.get(FRONTEND_DIST_ENV) or PROJECT_ROOT / "frontend" / "dist"
    key_file = os.environ.get(LINK_KEY_ENV) or PROJECT_ROOT / "servisflow-link.key"
    return build_app(
        make_session_factory(engine),
        SystemClock(),
        Path(dist),
        link_key=load_link_key(Path(key_file)),
    )
