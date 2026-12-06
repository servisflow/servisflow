"""Her servis fonksiyonu önce yetki denetler (ADR-009, NFR-04).

`services/` altında `actor` parametresi alan her açık fonksiyonun ilk deyimi
(belge dizesinden sonra) `require(actor, Action.X)` olmalı ve `X`
PERMISSIONS'ta bulunmalıdır. Muafiyetler tek sözlükte, gerekçesiyle durur.
"""

import ast
from pathlib import Path

import pytest

from servisflow.services.access import PERMISSIONS, Action

pytestmark = pytest.mark.req("NFR-04")

SERVICES = Path(__file__).resolve().parents[2] / "src" / "servisflow" / "services"
EXEMPT = {
    "servisflow.services.workflow.transition": "TRANSITIONS tablosu denetler",
    "servisflow.services.access.require": "yetki denetiminin kendisi",
    "servisflow.services.access.require_assigned": "sahiplik denetiminin kendisi",
}
MESSAGE = (
    "Şu servis fonksiyonları ilk iş `access.require(actor, Action.X)` çağırmıyor"
    " ya da X PERMISSIONS'ta yok (ADR-009):"
)


def _params(func):
    args = func.args
    return {a.arg for a in args.posonlyargs + args.args + args.kwonlyargs}


def actor_functions(source, module):
    """`actor` alan açık fonksiyonlar: {tam ad: düğüm}."""
    return {
        f"{module}.{node.name}": node
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef)
        and not node.name.startswith("_")
        and "actor" in _params(node)
    }


def required_action(func):
    """İlk deyim `require(actor, Action.X)` ise X'i, değilse None döner."""
    body = func.body
    if ast.get_docstring(func) is not None:
        body = body[1:]
    call = body[0].value if body and isinstance(body[0], ast.Expr) else None
    if (
        not isinstance(call, ast.Call)
        or getattr(call.func, "id", getattr(call.func, "attr", None)) != "require"
    ):
        return None
    match call.args:
        case [ast.Name(id="actor"), ast.Attribute(value=ast.Name(id="Action"))]:
            return call.args[1].attr
    return None


def is_guarded(func):
    name = required_action(func)
    return name in Action.__members__ and Action[name] in PERMISSIONS


def all_actor_functions():
    found = {}
    for path in sorted(SERVICES.rglob("*.py")):
        module = "servisflow." + ".".join(
            path.relative_to(SERVICES.parent).with_suffix("").parts
        )
        found |= actor_functions(path.read_text(encoding="utf-8"), module)
    return found


def test_her_aktorlu_servis_fonksiyonu_once_yetki_denetler():
    missing = [
        name
        for name, func in all_actor_functions().items()
        if name not in EXEMPT and not is_guarded(func)
    ]
    assert not missing, f"{MESSAGE} {', '.join(missing)}"


def test_muafiyetler_var_olan_fonksiyonlardir():
    assert set(EXEMPT) <= set(all_actor_functions())


def _only(source):
    (func,) = actor_functions(source, "m").values()
    return func


@pytest.mark.parametrize(
    "source",
    [
        "def f(session, actor):\n    require(actor, Action.VIEW_BOARD)\n",
        'def f(s, actor):\n    """Belge."""\n    require(actor, Action.VIEW_BOARD)\n',
        "def f(s, *, actor):\n    access.require(actor, Action.CLOSE_WORK_ORDER)\n",
    ],
)
def test_dogru_kalip_gecer(source):
    assert is_guarded(_only(source))


@pytest.mark.parametrize(
    "source",
    [
        "def f(session, actor):\n    return 1\n",
        "def f(session, actor):\n    x = 1\n    require(actor, Action.VIEW_BOARD)\n",
        "def f(session, actor):\n    require(actor, Action.FLY)\n",
        "def f(session, actor):\n    require(other, Action.VIEW_BOARD)\n",
        "def f(session, actor):\n    require_assigned(actor, 1)\n",
    ],
)
def test_eksik_ya_da_gec_denetim_kalir(source):
    assert not is_guarded(_only(source))


def test_ozel_ve_aktorsuz_fonksiyonlar_taranmaz():
    source = "def _f(actor):\n    pass\ndef g(session):\n    pass\n"
    assert actor_functions(source, "m") == {}
