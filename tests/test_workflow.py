"""İş emri durum makinesi (BR-12, FR-07, KT-1, YN-02, ADR-010).

Beklenen tetikleyiciler BR-12'deki tablodan elle yazıldı. "Teslime hazır ->
Teslim edildi" danışmanın kapanışıdır, ama ADR-010'a göre kapanış servisi
denetimlerden sonra geçişi SYSTEM ile yapar; tablo bu yüzden SYSTEM yazar.
"""

from datetime import timedelta
from itertools import product

import pytest
from factories import make_line, make_staff, make_work_order
from sqlalchemy import func, select, update

from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.repository.models import StatusChange, WorkOrder
from servisflow.services.access import SYSTEM, Actor, Role
from servisflow.services.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.workflow import Status, history, is_late, transition

M, A, T, S = "manager", "advisor", "technician", "system"

EXPECTED = {
    ("open", "diagnosis"): {M, A},
    ("open", "in_progress"): {M, A},
    ("diagnosis", "in_progress"): {T},
    ("diagnosis", "awaiting_approval"): {S},
    ("in_progress", "awaiting_approval"): {S},
    ("awaiting_approval", "in_progress"): {S},
    ("awaiting_approval", "diagnosis"): {M, A},
    ("in_progress", "awaiting_parts"): {M, A, T},
    ("awaiting_parts", "in_progress"): {M, A, T},
    ("in_progress", "ready"): {T},
    ("ready", "delivered"): {S},
    ("open", "cancelled"): {M, A},
    ("diagnosis", "cancelled"): {M, A},
    ("awaiting_approval", "cancelled"): {M, A},
}
STATUSES = [
    "open",
    "diagnosis",
    "awaiting_approval",
    "in_progress",
    "awaiting_parts",
    "ready",
    "delivered",
    "cancelled",
]
REASON = "Müşteri vazgeçti."


@pytest.fixture
def staff(session):
    return {
        M: make_staff(session, Role.MANAGER),
        A: make_staff(session, Role.ADVISOR),
        T: make_staff(session, Role.TECHNICIAN),
    }


def actor_of(staff, kind):
    if kind == S:
        return SYSTEM
    return Actor(staff_id=staff[kind].id, role=Role(kind))


def put_in(session, clock, work_order, status):
    """Test hazırlığı: iş emrini doğrudan istenen duruma koyar."""
    closed = status in ("delivered", "cancelled")
    session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == work_order.id)
        .values(
            status=status,
            closed_at=clock.now() if closed else None,
            cancel_reason=REASON if status == "cancelled" else None,
        )
    )
    session.refresh(work_order)


def changes(session, work_order):
    return session.scalar(
        select(func.count())
        .select_from(StatusChange)
        .where(StatusChange.work_order_id == work_order.id)
    )


@pytest.fixture
def work_order(session, clock, staff):
    return make_work_order(session, clock, staff[A], technician=staff[T])


CELLS = [
    (source, target, kind)
    for source, target in product(STATUSES, STATUSES)
    if source != target
    for kind in (M, A, T, S)
]


def _cell_id(cell):
    source, target, kind = cell
    return f"{source}->{target}-{kind}"


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("source, target, kind", CELLS, ids=map(_cell_id, CELLS))
def test_gecis_tablosunun_her_hucresi(
    session, clock, staff, work_order, source, target, kind
):
    put_in(session, clock, work_order, source)
    if (source, target) == ("awaiting_approval", "in_progress"):
        make_line(session, clock, work_order, "approved")
    if target == "awaiting_approval":
        make_line(session, clock, work_order, "proposed")
    allowed = EXPECTED.get((source, target))
    act = actor_of(staff, kind)
    reason = REASON if target == "cancelled" else None

    if allowed is None:
        with pytest.raises(ConflictError):
            transition(session, clock, act, work_order.id, Status(target), reason)
    elif kind not in allowed:
        with pytest.raises(PermissionDeniedError):
            transition(session, clock, act, work_order.id, Status(target), reason)
    else:
        result = transition(session, clock, act, work_order.id, Status(target), reason)
        assert result.status == target
        assert changes(session, work_order) == 1
        return
    session.refresh(work_order)
    assert work_order.status == source
    assert changes(session, work_order) == 0


@pytest.mark.req("FR-07")
def test_gecisin_zamani_ve_yapani_kaydedilir(session, clock, staff, work_order):
    advisor = actor_of(staff, A)
    clock.advance(timedelta(minutes=5))
    transition(session, clock, advisor, work_order.id, Status.DIAGNOSIS)

    (row,) = history(session, advisor, work_order.id)
    assert (row.from_status, row.to_status) == ("open", "diagnosis")
    assert row.staff_id == staff[A].id
    assert row.changed_at == clock.now()


@pytest.mark.req("FR-07")
def test_sistem_gecisinde_yapan_bos_kalir(session, clock, staff, work_order):
    put_in(session, clock, work_order, "diagnosis")
    make_line(session, clock, work_order, "proposed")
    transition(session, clock, SYSTEM, work_order.id, Status.AWAITING_APPROVAL)
    (row,) = history(session, actor_of(staff, A), work_order.id)
    assert row.staff_id is None


@pytest.mark.req("FR-07")
def test_gecmis_sirasiyla_gorunur(session, clock, staff, work_order):
    path = [
        (A, Status.DIAGNOSIS),
        (T, Status.IN_PROGRESS),
        (T, Status.AWAITING_PARTS),
        (A, Status.IN_PROGRESS),
        (T, Status.READY),
        (S, Status.DELIVERED),
    ]
    for kind, target in path:
        clock.advance(timedelta(minutes=1))
        transition(session, clock, actor_of(staff, kind), work_order.id, target)
    rows = history(session, actor_of(staff, T), work_order.id)
    assert [r.to_status for r in rows] == [target for _, target in path]
    assert rows == sorted(rows, key=lambda r: r.changed_at)


@pytest.mark.req("FR-07")
def test_ayni_andaki_gecisler_kayit_sirasiyla_gelir(session, clock, staff, work_order):
    advisor = actor_of(staff, A)
    transition(session, clock, advisor, work_order.id, Status.IN_PROGRESS)
    transition(session, clock, advisor, work_order.id, Status.AWAITING_PARTS)
    rows = history(session, advisor, work_order.id)
    assert [r.to_status for r in rows] == ["in_progress", "awaiting_parts"]


@pytest.mark.req("FR-07")
def test_acik_is_emri_dogrudan_teslim_edilemez(session, clock, staff, work_order):
    with pytest.raises(ConflictError):
        transition(session, clock, SYSTEM, work_order.id, Status.DELIVERED)


@pytest.mark.req("NFR-07")
def test_ayni_gecis_ikinci_kez_bir_sey_degistirmez(session, clock, staff, work_order):
    advisor = actor_of(staff, A)
    transition(session, clock, advisor, work_order.id, Status.DIAGNOSIS)
    again = transition(session, clock, advisor, work_order.id, Status.DIAGNOSIS)
    assert again.status == "diagnosis"
    assert changes(session, work_order) == 1


REPEATS = [(status, kind) for status in STATUSES for kind in (M, A, T, S)]


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("status, kind", REPEATS, ids=[f"{s}-{k}" for s, k in REPEATS])
def test_hedef_durumdaki_tekrar_yalniz_o_duruma_gecebilene_basarilidir(
    session, clock, staff, work_order, status, kind
):
    """İki sekmenin aynı geçişi idempotenttir; o duruma geçiremeyen rol reddedilir."""
    put_in(session, clock, work_order, status)
    act = actor_of(staff, kind)
    reason = REASON if status == "cancelled" else None
    triggers = [roles for (_, target), roles in EXPECTED.items() if target == status]
    if not triggers:
        with pytest.raises(ConflictError):
            transition(session, clock, act, work_order.id, Status(status), reason)
    elif not any(kind in roles for roles in triggers):
        with pytest.raises(PermissionDeniedError):
            transition(session, clock, act, work_order.id, Status(status), reason)
    else:
        result = transition(session, clock, act, work_order.id, Status(status), reason)
        assert result.status == status
    assert changes(session, work_order) == 0


@pytest.mark.req("NFR-04")
def test_teknisyen_baskasinin_is_emrinde_gecis_yapamaz(session, clock, work_order):
    other = make_staff(session, Role.TECHNICIAN)
    put_in(session, clock, work_order, "diagnosis")
    with pytest.raises(PermissionDeniedError):
        transition(
            session,
            clock,
            Actor(other.id, Role.TECHNICIAN),
            work_order.id,
            Status.IN_PROGRESS,
        )


def test_olmayan_is_emri(session, clock, staff):
    with pytest.raises(NotFoundError):
        transition(session, clock, actor_of(staff, A), 999, Status.DIAGNOSIS)


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("reason", [None, "", "   ", "x" * 201])
def test_iptal_gerekcesiz_ya_da_uzun_gerekceyle_yapilamaz(
    session, clock, staff, work_order, reason
):
    with pytest.raises(ValidationError):
        transition(
            session, clock, actor_of(staff, A), work_order.id, Status.CANCELLED, reason
        )


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("reason", ["\x00", "\x01", "Müşteri\x1bvazgeçti"])
def test_iptal_gerekcesi_denetim_karakteri_iceremez(
    session, clock, staff, work_order, reason
):
    """Gerekçe ekranda görünmeyen karakter taşımaz; NUL veritabanı kısıtına
    takılıp 500 verirdi. Gerekçe her metin alanı gibi `clean_text`'ten geçer."""
    with pytest.raises(ValidationError, match="denetim karakteri"):
        transition(
            session, clock, actor_of(staff, A), work_order.id, Status.CANCELLED, reason
        )
    assert session.get(WorkOrder, work_order.id).status == "open"


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("reason", ["\x1fMüşteri vazgeçti", "Müşteri vazgeçti\t"])
def test_iptal_gerekcesinin_kenarindaki_denetim_karakteri_reddedilir(
    session, clock, staff, work_order, reason
):
    with pytest.raises(ValidationError, match="denetim karakteri"):
        transition(
            session, clock, actor_of(staff, A), work_order.id, Status.CANCELLED, reason
        )
    assert session.get(WorkOrder, work_order.id).status == "open"


@pytest.mark.req("BR-12")
def test_iptal_gerekceyi_ve_kapanis_zamanini_yazar(session, clock, staff, work_order):
    reason = "x" * 200
    result = transition(
        session, clock, actor_of(staff, A), work_order.id, Status.CANCELLED, reason
    )
    assert result.cancel_reason == reason
    assert result.closed_at == clock.now()


@pytest.mark.req("BR-14")
def test_teslim_kapanis_zamanini_yazar(session, clock, staff, work_order):
    put_in(session, clock, work_order, "ready")
    clock.advance(timedelta(hours=2))
    result = transition(session, clock, SYSTEM, work_order.id, Status.DELIVERED)
    assert result.closed_at == clock.now()


@pytest.mark.req("BR-12")
def test_onerilen_kalem_varken_ek_is_yok_denemez(session, clock, staff, work_order):
    put_in(session, clock, work_order, "diagnosis")
    make_line(session, clock, work_order, "proposed")
    with pytest.raises(ConflictError):
        transition(
            session, clock, actor_of(staff, T), work_order.id, Status.IN_PROGRESS
        )


@pytest.mark.req("BR-10")
@pytest.mark.parametrize("source", ["diagnosis", "in_progress"])
@pytest.mark.parametrize("price", [None, "missing"], ids=["fiyatsiz", "kalem-yok"])
def test_fiyatsiz_ya_da_onerisiz_onay_istenmez(
    session, clock, staff, work_order, source, price
):
    """UC-06 2a: fiyatı eksik önerilen kalem varken ya da önerilen kalem
    yokken iş emri Onay bekliyor'a geçmez (BR-10)."""
    put_in(session, clock, work_order, source)
    if price is None:
        make_line(session, clock, work_order, "proposed").unit_price_kurus = None
        session.flush()
    with pytest.raises(ConflictError):
        transition(session, clock, SYSTEM, work_order.id, Status.AWAITING_APPROVAL)
    session.refresh(work_order)
    assert work_order.status == source


@pytest.mark.req("BR-12")
def test_onerilen_kalem_varken_isler_bitti_denemez(session, clock, staff, work_order):
    """Biçimsel modeldeki `WorkDone`: önerilen kalem varken Teslime hazır olmaz.

    Olmasaydı iş emri kapanamaz (KT-3) ve önerilen kalem karara bağlanamazdı,
    çünkü Teslime hazır'dan Onay bekliyor'a geçiş yoktur."""
    put_in(session, clock, work_order, "in_progress")
    make_line(session, clock, work_order, "proposed")
    with pytest.raises(ConflictError):
        transition(session, clock, actor_of(staff, T), work_order.id, Status.READY)
    session.refresh(work_order)
    assert work_order.status == "in_progress"


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("target", ["diagnosis", "in_progress"])
def test_teknisyen_atanmadan_acik_is_emri_ilerlemez(session, clock, staff, target):
    """BR-12: Açık'tan çıkışı danışman "teknisyen atayınca" tetikler."""
    unassigned = make_work_order(session, clock, staff[A])
    with pytest.raises(ConflictError):
        transition(session, clock, actor_of(staff, A), unassigned.id, Status(target))
    session.refresh(unassigned)
    assert unassigned.status == "open"


@pytest.mark.req("BR-12")
def test_onayli_kalem_varken_onay_bekleyen_iptal_edilemez(
    session, clock, staff, work_order
):
    put_in(session, clock, work_order, "awaiting_approval")
    make_line(session, clock, work_order, "approved")
    with pytest.raises(ConflictError):
        transition(
            session, clock, actor_of(staff, A), work_order.id, Status.CANCELLED, REASON
        )


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    "lines, target",
    [
        (["approved", "approved"], "in_progress"),  # KT-1 kural 1
        (["approved", "deferred"], "in_progress"),  # KT-1 kural 2 ve 3
        (["deferred", "deferred"], None),  # KT-1 kural 4: Onay bekliyor kalır
    ],
)
def test_kt1_musteri_kararindan_sonra_durum(session, clock, work_order, lines, target):
    put_in(session, clock, work_order, "awaiting_approval")
    for status in lines:
        make_line(session, clock, work_order, status)
    if target is None:
        with pytest.raises(ConflictError):
            transition(session, clock, SYSTEM, work_order.id, Status.IN_PROGRESS)
        session.refresh(work_order)
        assert work_order.status == "awaiting_approval"
    else:
        result = transition(session, clock, SYSTEM, work_order.id, Status.IN_PROGRESS)
        assert result.status == target


@pytest.mark.req("FR-07")
def test_teknisyen_baskasinin_gecmisini_goremez(session, clock, work_order):
    other = make_staff(session, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        history(session, Actor(other.id, Role.TECHNICIAN), work_order.id)


def test_olmayan_is_emrinin_gecmisi(session, staff):
    with pytest.raises(NotFoundError):
        history(session, actor_of(staff, A), 999)


@pytest.fixture
def two_sessions(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'yaris.db'}")
    prepare_database(engine)
    factory = make_session_factory(engine)
    with factory() as first, factory() as second:
        yield first, second
    engine.dispose()


@pytest.mark.req("NFR-07")
@pytest.mark.parametrize(
    "other_target, expect_conflict",
    [(Status.DIAGNOSIS, False), (Status.CANCELLED, True)],
)
def test_iki_sekmeden_ayni_anda_gecis(
    two_sessions, clock, other_target, expect_conflict
):
    """İkinci sekme eski durumu görür; tek koşullu güncelleme yarışı çözer (R-10)."""
    first, second = two_sessions
    advisor_row = make_staff(first, Role.ADVISOR)
    technician = make_staff(first, Role.TECHNICIAN)
    work_order = make_work_order(first, clock, advisor_row, technician)
    first.commit()
    advisor = Actor(advisor_row.id, Role.ADVISOR)
    stale = first.get(WorkOrder, work_order.id)
    assert stale.status == "open"

    reason = REASON if other_target == Status.CANCELLED else None
    transition(second, clock, advisor, work_order.id, other_target, reason)
    second.commit()

    if expect_conflict:
        with pytest.raises(ConflictError):
            transition(first, clock, advisor, work_order.id, Status.DIAGNOSIS)
    else:
        result = transition(first, clock, advisor, work_order.id, Status.DIAGNOSIS)
        assert result.status == "diagnosis"
    first.commit()
    assert len(history(first, advisor, work_order.id)) == 1


@pytest.mark.req("BR-15")
@pytest.mark.parametrize(
    "promised_offset, status, late",
    [
        (None, "open", False),
        (timedelta(minutes=-1), "open", True),
        (timedelta(minutes=-1), "awaiting_parts", True),
        (timedelta(0), "open", False),
        (timedelta(minutes=1), "in_progress", False),
        (timedelta(minutes=-1), "delivered", False),
        (timedelta(minutes=-1), "cancelled", False),
    ],
)
def test_gecikti(clock, promised_offset, status, late):
    now = clock.now()
    promised = None if promised_offset is None else now + promised_offset
    work_order = WorkOrder(promised_at=promised, status=status)
    assert is_late(work_order, now) is late
