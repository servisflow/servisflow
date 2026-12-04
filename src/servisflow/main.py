"""Bileşim kökü: ortamdan ayarları okur ve katmanları bağlar (ADR-001, ADR-017).

Çalıştırma: uvicorn servisflow.main:create_app --factory
Ortam: SERVISFLOW_DB_URL (veritabanı), SERVISFLOW_FRONTEND_DIST (ön yüz
derlemesi; varsayılan <proje kökü>/frontend/dist).
"""

import os
import sys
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


def create_app() -> FastAPI:
    engine = make_engine()
    try:
        prepare_database(engine)
    except SchemaMismatchError as exc:
        engine.dispose()
        utf8_output()
        print(exc, file=sys.stderr)
        raise SystemExit(1) from exc
    dist = os.environ.get(FRONTEND_DIST_ENV) or PROJECT_ROOT / "frontend" / "dist"
    return build_app(make_session_factory(engine), SystemClock(), Path(dist))
