"""Komut satırı giriş noktaları tek yoldan çalışır: `servisflow.cli.run`.

Windows çıktıyı boruya ya da dosyaya ANSI kod sayfasıyla yazar; Türkçe mesaj
UnicodeEncodeError verir ya da bozuk görünür (NFR-13). `run` çıktıyı UTF-8'e
çevirir. Aynı düzeltme iki kez gerektiği için kural yapıya taşındı
(doğrulama çerçevesi 3.4, "Her düzeltmede").
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "servisflow"
MESSAGE = (
    "Komut satırı giriş noktası `from servisflow.cli import run` ile başlar ve "
    '`if __name__ == "__main__":` bloğunda yalnız `run(main)` çağırır'
)

pytestmark = pytest.mark.req("NFR-13")


def _is_main_guard(node: ast.stmt) -> bool:
    return (
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
    )


def _imports_run(tree: ast.Module) -> bool:
    return any(
        isinstance(node, ast.ImportFrom)
        and node.module == "servisflow.cli"
        and any(alias.name == "run" for alias in node.names)
        for node in tree.body
    )


def _calls_only_run(guard: ast.If) -> bool:
    return (
        len(guard.body) == 1
        and isinstance(guard.body[0], ast.Expr)
        and isinstance(guard.body[0].value, ast.Call)
        and isinstance(guard.body[0].value.func, ast.Name)
        and guard.body[0].value.func.id == "run"
    )


def _violations() -> list[str]:
    found = []
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for guard in filter(_is_main_guard, tree.body):
            if not (_imports_run(tree) and _calls_only_run(guard)):
                found.append(
                    f"{path.relative_to(SRC.parent).as_posix()}:{guard.lineno}"
                )
    return found


def test_giris_noktalari_servisflow_cli_run_kullanir():
    assert _violations() == [], f"{MESSAGE}: {_violations()}"


TOOLS = SRC.parents[1] / "tools"
TOOL_MESSAGE = (
    "Araç betiği `src/` dışında, `servisflow` paketi olmadan çalışır;"
    ' `if __name__ == "__main__":` bloğu `sys.stdout.reconfigure(encoding="utf-8")`'
    " ile başlar"
)


def _starts_with_utf8_stdout(guard: ast.If) -> bool:
    first = guard.body[0]
    return (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Call)
        and ast.unparse(first.value) == "sys.stdout.reconfigure(encoding='utf-8')"
    )


def test_arac_betikleri_utf8_yazar():
    found = [
        f"tools/{path.name}:{guard.lineno}"
        for path in sorted(TOOLS.glob("*.py"))
        for guard in filter(_is_main_guard, ast.parse(path.read_text("utf-8")).body)
        if not _starts_with_utf8_stdout(guard)
    ]
    assert found == [], f"{TOOL_MESSAGE}: {found}"


def test_giris_noktasi_vardir():
    """Tarama boş dönerse kural hiçbir şeyi denetlemiyor demektir."""
    guards = [
        path
        for path in SRC.rglob("*.py")
        if any(map(_is_main_guard, ast.parse(path.read_text("utf-8")).body))
    ]
    assert len(guards) >= 3
