"""Yasak API kuralları (doğrulama çerçevesi Bölüm 3.2; kalite kapıları, 4. adım).

Kurallar:
- KURAL-SAAT: `services` altında sistem saati okunmaz (BR-15, ADR-004).
  `services/clock.py` saatin tek kaynağıdır ve muaftır.
- KURAL-FLOAT: `services` ve `repository` altında `float` adı ve ondalıklı
  sabit yoktur (BR-01, ADR-003).
- KURAL-BOLME: `services/money.py` içinde `/` yoktur; tamsayı bölme kullanılır.

Kullanım: python tools/check_forbidden_api.py src
Çıktı: <yol>:<satır>: <KURAL> <mesaj>. Bulgu yoksa çıkış kodu 0, varsa 1.
"""

import ast
import sys
from pathlib import Path

CLOCK_CALLS = {
    "datetime.datetime.now",
    "datetime.datetime.utcnow",
    "datetime.datetime.today",
    "datetime.date.today",
    "time.time",
}
SAAT = (
    "KURAL-SAAT",
    "Servis saati doğrudan okumaz: `services.clock.Clock` parametresi alın"
    " ve `clock.now()` çağırın (BR-15, ADR-004).",
)
FLOAT = (
    "KURAL-FLOAT",
    "Para ve miktarda float yok: kuruş int kullanın; girdiyi"
    " `services.money.to_kurus` ya da `to_x100` ile çevirin (BR-01, ADR-003).",
)
BOLME = (
    "KURAL-BOLME",
    "Para modülünde `/` yok: tamsayı bölme `//` kullanın,"
    " örnek `services.money.line_net_kurus` (ADR-003).",
)


SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)


def _own_nodes(scope):
    """Kapsamın kendi düğümleri; iç kapsamların gövdesine inmez, onları da verir."""
    pending = list(ast.iter_child_nodes(scope))
    while pending:
        node = pending.pop()
        yield node
        if not isinstance(node, SCOPES):
            pending.extend(ast.iter_child_nodes(node))


def _aliases(scope):
    """Kapsamda içe aktarılan adların tam adları: `from datetime import date`
    -> `datetime.date`. Fonksiyon içindeki import yalnız o fonksiyonda geçerlidir."""
    names = {}
    for node in _own_nodes(scope):
        if isinstance(node, ast.Import):
            for alias in node.names:
                head = alias.name.split(".")[0]
                names[alias.asname or head] = alias.name if alias.asname else head
        elif isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                names[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return names


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return base and f"{base}.{node.attr}"
    return None


def _clock_reads(scope, outer=None):
    """Adları kapsam kapsam çözer; iç kapsam dışarıdaki adları görür ve gölgeler."""
    aliases = {**(outer or {}), **_aliases(scope)}
    for node in _own_nodes(scope):
        if isinstance(node, SCOPES):
            yield from _clock_reads(node, aliases)
            continue
        dotted = _dotted(node) if isinstance(node, (ast.Name, ast.Attribute)) else None
        if dotted:
            head, _, rest = dotted.partition(".")
            full = ".".join(filter(None, [aliases.get(head, head), rest]))
            if full in CLOCK_CALLS:
                yield node.lineno, SAAT


def _floats(tree):
    for node in ast.walk(tree):
        is_name = isinstance(node, ast.Name) and node.id == "float"
        is_literal = isinstance(node, ast.Constant) and isinstance(node.value, float)
        if is_name or is_literal:
            yield node.lineno, FLOAT


def _divisions(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.BinOp, ast.AugAssign)) and isinstance(
            node.op, ast.Div
        ):
            yield node.lineno, BOLME


def _rules_for(parts):
    if "services" in parts:
        if parts[-2:] != ("services", "clock.py"):
            yield _clock_reads
        yield _floats
        if parts[-2:] == ("services", "money.py"):
            yield _divisions
    elif "repository" in parts:
        yield _floats


def check(root):
    """Kökün altındaki her Python dosyasını denetler; bulguları satır olarak döner."""
    root = Path(root)
    findings = []
    for path in sorted(root.rglob("*.py")):
        parts = path.relative_to(root).parts
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for rule in _rules_for(parts):
            for line, (code, message) in rule(tree):
                findings.append(f"{path.as_posix()}:{line}: {code} {message}")
    return findings


def main(argv):
    findings = [f for root in argv for f in check(root)]
    for finding in findings:
        print(finding)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
