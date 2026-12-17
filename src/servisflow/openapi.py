"""Ön yüzün API türleri için OpenAPI belgesi (ADR-018).

Kullanım: python -m servisflow.openapi <çıktı.json>
Uygulamada /openapi.json kapalıdır; belge `app.openapi()` ile doğrudan üretilir.
"""

import json
import sys
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from servisflow.api.app import build_app
from servisflow.cli import run
from servisflow.services.clock import SystemClock


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("Kullanım: python -m servisflow.openapi <çıktı.json>", file=sys.stderr)
        return 2
    schema = build_app(sessionmaker(), SystemClock(), None).openapi()
    text = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"
    Path(argv[0]).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    run(main)
