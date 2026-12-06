"""Servis, metni `clean_text`'e kırpmadan ve teke indirmeden verir (FR-02, FR-10).

`clean_text` denetim karakterini boşluk atılmadan önce arar. Servis metni
önce `strip()`, `split()` ya da `replace()` ile değiştirirse sekme, satır
sonu ve `\\x1c`–`\\x1f` kaybolur ya da boşluğa döner, sonra denetimden geçer.
`services` altında `clean_text`'e (doğrudan ya da `_field` gibi bir
yardımcıyla) giden her argümana bakılır: argüman böyle bir çağrı ya da aynı
fonksiyonda böyle bir çağrıdan atanmış bir ad olmamalıdır.
"""

import ast
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("FR-02")

SERVICES = Path(__file__).resolve().parents[2] / "src" / "servisflow" / "services"
NORMALISERS = {"strip", "lstrip", "rstrip", "split", "replace", "join"}
MESSAGE = (
    "Metni clean_text'e olduğu gibi verin; boşluğu teke indirmek için"
    " clean_text(..., collapse=True) kullanın. Şu satırlar metni önce değiştiriyor:"
)


def _normalises(node):
    return any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr in NORMALISERS
        for n in ast.walk(node)
    )


def _normalised_names(function):
    return {
        target.id
        for node in ast.walk(function)
        if isinstance(node, ast.Assign) and _normalises(node.value)
        for target in node.targets
        if isinstance(target, ast.Name)
    }


def _text_argument(call):
    """`clean_text(metin, ...)` ya da `_field(alan, clean_text, metin, ...)`
    çağrısındaki metin argümanı; çağrı clean_text'e gitmiyorsa None."""
    names = [call.func, *call.args]
    for index, node in enumerate(names):
        if isinstance(node, ast.Name) and node.id == "clean_text":
            return names[index + 1] if index + 1 < len(names) else None
    return None


def violations(source, path="ornek.py"):
    found = []
    for function in ast.walk(ast.parse(source)):
        if not isinstance(function, ast.FunctionDef):
            continue
        normalised = _normalised_names(function)
        for call in ast.walk(function):
            text = _text_argument(call) if isinstance(call, ast.Call) else None
            if text is None:
                continue
            named = isinstance(text, ast.Name) and text.id in normalised
            if named or _normalises(text):
                found.append(f"{path}:{call.lineno}")
    return found


BAD = [
    "def f(v):\n    t = ' '.join(v.split())\n    return clean_text(t, 1, 9, 'm')\n",
    "def f(v):\n    return clean_text(v.strip(), 1, 9, 'm')\n",
    "def f(v):\n    t = (v or '').strip()\n    return _field('a', clean_text, t, 1)\n",
]


@pytest.mark.parametrize("source", BAD)
def test_once_degistirilen_metin_bulunur(source):
    assert len(violations(source)) == 1


def test_oldugu_gibi_verilen_metin_gecer():
    source = "def f(v):\n    return clean_text(v, 1, 9, 'm', collapse=True)\n"
    assert violations(source) == []


def test_servisler_metni_once_degistirmez():
    found = [
        line
        for path in sorted(SERVICES.glob("*.py"))
        for line in violations(path.read_text(encoding="utf-8"), path.name)
    ]
    assert found == [], f"{MESSAGE} {found}"
