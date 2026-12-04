"""İş emri durumu yalnız `services.workflow.transition()` ile değişir (BR-12, ADR-010).

`src/` altında `services/workflow.py` dışındaki her dosyada şunları arar:
`.status` alanına atama, `WorkOrder(...)`/`.values(...)`/`update(...)`/
`insert(...)` çağrısında `status=` ya da `{"status": ...}`, ve
`setattr(..., "status", ...)`.
"""

import ast
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("BR-12")

SRC = Path(__file__).resolve().parents[2] / "src" / "servisflow"
OWNER = SRC / "services" / "workflow.py"
WRITE_CALLS = {"WorkOrder", "values", "update", "insert"}
MESSAGE = (
    "İş emri durumunu yalnız `services.workflow.transition()` değiştirir"
    " (BR-12, ADR-010). Şu satırlar status alanına yazıyor:"
)


def _callee(call):
    func = call.func
    return func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)


def _is_status_key(node):
    return isinstance(node, ast.Dict) and any(
        isinstance(k, ast.Constant) and k.value == "status" for k in node.keys
    )


def _writes_in_call(call):
    name = _callee(call)
    if name in WRITE_CALLS:
        return any(k.arg == "status" for k in call.keywords) or any(
            _is_status_key(a) for a in call.args
        )
    if name == "setattr" and len(call.args) >= 2:
        key = call.args[1]
        return isinstance(key, ast.Constant) and key.value == "status"
    return False


def status_writes(source):
    """Kaynakta durum alanına yazan satırların numaraları."""
    lines = []
    for node in ast.walk(ast.parse(source)):
        stored = (
            isinstance(node, ast.Attribute)
            and node.attr == "status"
            and isinstance(node.ctx, ast.Store)
        )
        if stored or (isinstance(node, ast.Call) and _writes_in_call(node)):
            lines.append(node.lineno)
    return lines


def test_durumu_yalniz_workflow_yazar():
    found = [
        f"{path.relative_to(SRC.parent).as_posix()}:{line}"
        for path in sorted(SRC.rglob("*.py"))
        if path != OWNER
        for line in status_writes(path.read_text(encoding="utf-8"))
    ]
    assert not found, f"{MESSAGE} {', '.join(found)}"


def test_workflow_durumu_gercekten_yaziyor():
    """Tarayıcı kör değil: izin verilen tek yerde yazmayı görür."""
    assert status_writes(OWNER.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "source",
    [
        "work_order.status = 'ready'",
        "work_order.status += 'x'",
        "a.status, b = 'ready', 1",
        "WorkOrder(number='1', status='ready')",
        "session.execute(update(WorkOrder).values(status='ready'))",
        "session.execute(update(WorkOrder).values({'status': 'ready'}))",
        "session.query(WorkOrder).update({'status': 'ready'})",
        "session.execute(insert(WorkOrder).values(status='open'))",
        "setattr(work_order, 'status', 'ready')",
        "session.execute(update(WorkOrder).values({WorkOrder.status: 'ready'}))",
        "session.execute(update(WorkOrder).values(payload))",
        "session.execute(update(WorkOrder).values(**payload))",
        "session.execute(update(WorkOrder).values({**payload}))",
        "session.execute(text('UPDATE work_order SET status = :s'), {'s': 'x'})",
        'session.execute(text(f"update work_order set closed_at = 1, status = {s}"))',
        "session.execute(text('INSERT INTO work_order (id, status) VALUES (1, 2)'))",
    ],
)
def test_tarayici_yazma_kaliplarini_bulur(source):
    assert status_writes(source) == [1]


@pytest.mark.parametrize(
    "source",
    [
        "x = work_order.status",
        "line.approval_status = 'approved'",
        "status = Status.OPEN",
        "WorkOrderOut(status=work_order.status)",
        "select(WorkOrder).where(WorkOrder.status == 'open')",
        "Response(status_code=204)",
        "session.execute(update(Staff).values(active=False))",
        "for path in schema['paths'].values(): pass",
        "text('SELECT status FROM work_order')",
        "CheckConstraint(\"status <> 'cancelled' OR cancel_reason IS NOT NULL\")",
    ],
)
def test_tarayici_okumayi_yazma_saymaz(source):
    assert status_writes(source) == []
