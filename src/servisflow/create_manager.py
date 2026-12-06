"""İlk yönetici hesabını açan kurulum betiği (K1, FR-02, ADR-006).

Kullanım: python -m servisflow.create_manager --full-name "<ad>" --username <ad>
Parola terminalde iki kez sorulur ve ekrana yazılmaz. Terminal yoksa
(boru, otomasyon) standart girdiden iki satır okunur; Windows'ta getpass
boruyu okumaz. Veritabanı yoksa kurulur (ADR-014).
"""

import argparse
import getpass
import sys

from servisflow.repository.db import (
    SchemaMismatchError,
    make_engine,
    make_session_factory,
    prepare_database,
)
from servisflow.services.auth import create_first_manager
from servisflow.services.errors import ServisFlowError


def _read_passwords(stdin) -> tuple[str, str]:
    if stdin.isatty():
        return getpass.getpass("Parola: "), getpass.getpass("Parola (tekrar): ")
    # Windows PowerShell 5.1 boruya UTF-8 BOM ekler; parolanın parçası değildir.
    first = stdin.readline().removeprefix("﻿")
    return first.rstrip("\r\n"), stdin.readline().rstrip("\r\n")


def main(argv: list[str] | None = None, stdin=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m servisflow.create_manager",
        description="İlk yönetici hesabını açar.",
    )
    parser.add_argument("--full-name", required=True, help="Ad ve soyad")
    parser.add_argument("--username", required=True, help="Kullanıcı adı")
    args = parser.parse_args(argv)
    password, again = _read_passwords(stdin or sys.stdin)
    if password != again:
        print("Parolalar eşleşmiyor.", file=sys.stderr)
        return 1
    engine = make_engine()
    try:
        prepare_database(engine)
        with make_session_factory(engine).begin() as session:
            create_first_manager(session, args.full_name, args.username, password)
    except (SchemaMismatchError, ServisFlowError) as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    print(f"Yönetici hesabı açıldı: {args.username.strip()}")
    return 0


if __name__ == "__main__":
    # Windows boruyu ve dosyayı ANSI kod sayfasıyla açar; Türkçe mesaj yazılamaz.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
