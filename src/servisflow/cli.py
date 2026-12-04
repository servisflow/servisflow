"""Komut satırı giriş noktalarının tek yolu (NFR-13).

Windows, çıktı boruya ya da dosyaya yönlenince onu ANSI kod sayfasıyla açar;
Türkçe mesaj UnicodeEncodeError verir ya da kaçış dizisine döner. Bu modül
çıktıyı UTF-8'e çevirir. `tests/architecture/test_entry_points.py` her
`if __name__ == "__main__":` bloğunun `run(main)` olmasını ister.
"""

import sys
from collections.abc import Callable
from typing import NoReturn


def utf8_output() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def run(main: Callable[[], int]) -> NoReturn:
    """Girdi de UTF-8 okunur: boruyla gelen Türkçe parola ANSI kod sayfasıyla
    çözülürse yanlış parola özetlenir."""
    utf8_output()
    sys.stdin.reconfigure(encoding="utf-8")
    sys.exit(main())
