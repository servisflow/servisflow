"""İş emri, kalemler ve atölye panosu (UC-04; FR-06, FR-07, FR-08).

Beklenen tutarlar BR-03 ve FR-06 metnindeki örneklerden ve elle yapılan
hesaptan gelir; özellik tabanlı test toplamları `Fraction` ile kesin
hesaplanan yarım yukarı yuvarlamayla karşılaştırır. Kişiler sentetiktir.
"""

import math
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

import pytest
from factories import make_line, make_staff, make_work_order
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from sqlalchemy import func, select, update

from servisflow.repository.codes import ApprovalStatus, LineKind
from servisflow.repository.models import LineItem, StatusChange, WorkOrder
from servisflow.services.access import Actor, Role
from servisflow.services.clock import ISTANBUL
from servisflow.services.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.workflow import Status
from servisflow.services.workorders import (
    LineInput,
    add_line,
    assign,
    board,
    change_status,
    delete_line,
    job_view,
    reschedule,
    technicians,
    totals,
    update_line,
    work_order_view,
)

REASON = "Müşteri vazgeçti."


def labor(hours="1", rate="1500", vat=20, description="Fren bakımı işçiliği"):
    return LineInput(LineKind.LABOR, description, Decimal(hours), Decimal(rate), vat)


def part(quantity="1", price="2400", vat=20, unit="takım", name="Ön balata takımı"):
    return LineInput(LineKind.PART, name, Decimal(quantity), Decimal(price), vat, unit)


@pytest.fixture
def people(session):
    return {
        "manager": make_staff(session, Role.MANAGER),
        "advisor": make_staff(session, Role.ADVISOR),
        "technician": make_staff(session, Role.TECHNICIAN),
    }


def actor(people, role):
    return Actor(people[role].id, Role(role))


@pytest.fixture
def advisor(people):
    return actor(people, "advisor")


@pytest.fixture
def tech(people):
    return actor(people, "technician")


@pytest.fixture
def work_order(session, clock, people):
    return make_work_order(session, clock, people["advisor"])


def later(clock, **delta):
    return clock.now() + timedelta(**delta)


def assigned(session, clock, advisor, people, work_order, needs_diagnosis=True):
    return assign(
        session,
        clock,
        advisor,
        work_order.id,
        people["technician"].id,
        later(clock, hours=6),
        needs_diagnosis,
    )


def put_in(session, clock, work_order, status):
    """Test hazırlığı: iş emrini doğrudan istenen duruma koyar."""
    closed = status in (Status.DELIVERED, Status.CANCELLED)
    session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == work_order.id)
        .values(
            status=status,
            closed_at=clock.now() if closed else None,
            cancel_reason=REASON if status == Status.CANCELLED else None,
        )
    )
    session.refresh(work_order)


def history_count(session, work_order):
    return session.scalar(
        select(func.count())
        .select_from(StatusChange)
        .where(StatusChange.work_order_id == work_order.id)
    )


# --- Tutarlar (BR-03, FR-06, NFR-08) -----------------------------------------


@pytest.mark.req("FR-06")
def test_fr06_ornegi_is_emri_toplami_4680_tl(session, clock, advisor, work_order):
    add_line(session, clock, advisor, work_order.id, labor("1", "1500"))
    add_line(session, clock, advisor, work_order.id, part("1", "2400"))
    view = work_order_view(session, clock, advisor, work_order.id)
    assert view.totals.approved.net_kurus == 390_000
    assert view.totals.approved.vat_kurus == 78_000
    assert view.totals.approved.total_kurus == 468_000


@pytest.mark.req("BR-03")
def test_br03_ornegi_033_x_1001_tl(session, clock, advisor, work_order):
    add_line(session, clock, advisor, work_order.id, part("0.33", "1001"))
    (line,) = work_order_view(session, clock, advisor, work_order.id).lines
    assert line.amounts.net_kurus == 33_033  # 330,33 TL
    assert line.amounts.vat_kurus == 6_607  # 66,066 -> 66,07 TL
    assert line.amounts.total_kurus == 39_640


@pytest.mark.req("BR-03")
@pytest.mark.parametrize("rate, vat", [(0, 0), (1, 1_000), (10, 10_000), (20, 20_000)])
def test_her_kdv_orani(session, clock, advisor, work_order, rate, vat):
    add_line(session, clock, advisor, work_order.id, part("1", "1000", rate))
    totals_ = work_order_view(session, clock, advisor, work_order.id).totals
    assert totals_.approved.vat_kurus == vat


@pytest.mark.req("BR-03")
def test_kdv_kalem_bazinda_yuvarlanir(session, clock, advisor, work_order):
    """İki kalemin KDV'si ayrı yuvarlanır: 0,05 TL'nin %10'u 0,005 -> 0,01."""
    for _ in range(2):
        add_line(session, clock, advisor, work_order.id, part("0.05", "1", 10))
    totals_ = work_order_view(session, clock, advisor, work_order.id).totals
    assert totals_.approved.net_kurus == 10
    assert totals_.approved.vat_kurus == 2  # toplamdan hesaplansa 1 olurdu


def half_up(numerator: int, denominator: int = 100) -> int:
    return math.floor(Fraction(numerator, denominator) + Fraction(1, 2))


lines_strategy = st.lists(
    st.tuples(
        st.integers(min_value=1, max_value=100_000),  # quantity_x100
        st.integers(min_value=1, max_value=1_000_000),  # birim fiyat, TL
        st.sampled_from([0, 1, 10, 20]),
        st.sampled_from(list(ApprovalStatus)),
    ),
    max_size=8,
)


@pytest.mark.req("BR-03")
@given(rows=lines_strategy)
@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_toplam_yalniz_onayli_kalemlerin_kesin_toplamidir(rows):
    lines = [
        LineItem(
            quantity_x100=q,
            unit_price_kurus=price * 100,
            vat_rate=rate,
            approval_status=status,
        )
        for q, price, rate, status in rows
    ]
    expected = {status: [0, 0] for status in ApprovalStatus}
    for q, price, rate, status in rows:
        net = half_up(q * price * 100)
        expected[status][0] += net
        expected[status][1] += half_up(net * rate)
    result = totals(lines)
    for status, amounts in (
        (ApprovalStatus.APPROVED, result.approved),
        (ApprovalStatus.PROPOSED, result.proposed),
        (ApprovalStatus.DEFERRED, result.deferred),
    ):
        assert [amounts.net_kurus, amounts.vat_kurus] == expected[status]
        assert amounts.total_kurus == sum(expected[status])
    assert totals(list(reversed(lines))) == result


@pytest.mark.req("BR-09")
def test_fiyatsiz_oneri_toplama_girmez_sayisi_gosterilir():
    priced = LineItem(
        quantity_x100=100,
        unit_price_kurus=1_000,
        vat_rate=20,
        approval_status="proposed",
    )
    unpriced = LineItem(
        quantity_x100=100,
        unit_price_kurus=None,
        vat_rate=20,
        approval_status="proposed",
    )
    result = totals([priced, unpriced])
    assert result.proposed.net_kurus == 1_000
    assert result.unpriced == 1


# --- Kalem sınırları (BR-02) --------------------------------------------------


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "line, field",
    [
        (part(price="0"), "unit_price_try"),
        (part(price="1000001"), "unit_price_try"),
        (part(price="10.50"), "unit_price_try"),
        (part(quantity="0"), "quantity"),
        (part(quantity="1000.01"), "quantity"),
        (part(quantity="0.001"), "quantity"),
        (labor(hours="0"), "quantity"),
        (labor(hours="100.01"), "quantity"),
        (labor(rate="0"), "unit_price_try"),
        (part(vat=18), "vat_rate"),
        (part(name="  "), "description"),
        (part(name="x" * 201), "description"),
        (part(unit=" "), "unit"),
        (part(unit="x" * 21), "unit"),
    ],
)
def test_sinir_disi_kalem_reddedilir(session, clock, advisor, work_order, line, field):
    with pytest.raises(ValidationError) as error:
        add_line(session, clock, advisor, work_order.id, line)
    assert error.value.field == field
    assert work_order_view(session, clock, advisor, work_order.id).lines == []


@pytest.mark.req("FR-06")
@pytest.mark.xfail(strict=True, reason="boşluk teke indirilip sonra denetleniyor")
@pytest.mark.parametrize("char", ["\n", "\t", "\x1f", "\x85"])
@pytest.mark.parametrize(
    "make, field",
    [
        (lambda c: part(name=f"Ön{c}balata"), "description"),
        (lambda c: part(unit=f"{c}takım"), "unit"),
    ],
)
def test_kalem_metni_bosluk_turu_denetim_karakteri_tasimaz(
    session, clock, advisor, work_order, make, field, char
):
    with pytest.raises(ValidationError) as error:
        add_line(session, clock, advisor, work_order.id, make(char))
    assert error.value.field == field


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "line, quantity_x100, unit_price_kurus",
    [
        (part(quantity="0.01", price="1"), 1, 100),
        (part(quantity="1000", price="1000000"), 100_000, 100_000_000),
        (labor(hours="100", rate="1"), 10_000, 100),
        (labor(hours="0.01", rate="1000000"), 1, 100_000_000),
    ],
)
def test_sinirdaki_kalem_kabul_edilir(
    session, clock, advisor, work_order, line, quantity_x100, unit_price_kurus
):
    item = add_line(session, clock, advisor, work_order.id, line)
    assert (item.quantity_x100, item.unit_price_kurus) == (
        quantity_x100,
        unit_price_kurus,
    )


@pytest.mark.req("FR-06")
def test_iscilik_birimi_saattir(session, clock, advisor, work_order):
    line = LineInput(
        LineKind.LABOR, "Yağ değişimi", Decimal("1.5"), Decimal("800"), 20, "adet"
    )
    item = add_line(session, clock, advisor, work_order.id, line)
    assert (item.unit, item.quantity_x100) == ("saat", 150)


# --- Kalemin onay durumu (BR-09, BR-10, BR-16) -------------------------------


@pytest.mark.req("BR-09")
def test_acik_is_emrine_eklenen_kalem_yuz_yuze_onaylidir(
    session, clock, advisor, work_order
):
    item = add_line(session, clock, advisor, work_order.id, part())
    assert (item.approval_status, item.approval_channel) == ("approved", "in_person")


@pytest.mark.req("BR-09")
@pytest.mark.parametrize("needs_diagnosis", [True, False])
def test_atamadan_sonra_eklenen_kalem_onerildi_baslar(
    session, clock, advisor, people, work_order, needs_diagnosis
):
    add_line(session, clock, advisor, work_order.id, part("1", "2400"))
    assigned(session, clock, advisor, people, work_order, needs_diagnosis)
    item = add_line(session, clock, advisor, work_order.id, labor("1", "1500"))
    assert (item.approval_status, item.approval_channel) == ("proposed", None)
    view = work_order_view(session, clock, advisor, work_order.id)
    assert view.totals.approved.total_kurus == 288_000  # yalnız parça
    assert view.totals.proposed.total_kurus == 180_000


@pytest.mark.req("BR-10")
@pytest.mark.parametrize("decided", ["approved", "deferred"])
def test_karar_verilmis_kalem_degistirilemez_ve_silinemez(
    session, clock, advisor, people, work_order, decided
):
    assigned(session, clock, advisor, people, work_order)
    line = make_line(session, clock, work_order, decided)
    with pytest.raises(ConflictError):
        update_line(session, advisor, line.id, part(price="1"))
    with pytest.raises(ConflictError):
        delete_line(session, advisor, line.id)
    session.refresh(line)
    assert (line.unit_price_kurus, line.approval_status) == (240_000, decided)


@pytest.mark.req("BR-10")
def test_onerilen_kalem_degistirilir_ve_tutari_yeniden_hesaplanir(
    session, clock, advisor, people, work_order
):
    assigned(session, clock, advisor, people, work_order)
    line = make_line(session, clock, work_order, "proposed")
    update_line(session, advisor, line.id, labor("2", "750", 10, "Disk tornalama"))
    (view_line,) = work_order_view(session, clock, advisor, work_order.id).lines
    assert view_line.line.kind == "labor"
    assert view_line.line.description == "Disk tornalama"
    assert view_line.amounts.net_kurus == 150_000
    assert view_line.amounts.vat_kurus == 15_000


@pytest.mark.req("BR-16")
def test_onerilen_kalem_silinir(session, clock, advisor, people, work_order):
    assigned(session, clock, advisor, people, work_order)
    line = make_line(session, clock, work_order, "proposed")
    assert delete_line(session, advisor, line.id) == work_order.id
    assert session.scalar(select(func.count()).select_from(LineItem)) == 0


@pytest.mark.req("BR-10")
@pytest.mark.parametrize(
    "status",
    [
        Status.AWAITING_APPROVAL,
        Status.AWAITING_PARTS,
        Status.READY,
        Status.DELIVERED,
        Status.CANCELLED,
    ],
)
def test_kalem_yalniz_acik_teshis_ve_islemde_eklenir_ve_degisir(
    session, clock, advisor, work_order, status
):
    line = make_line(session, clock, work_order, "proposed")
    put_in(session, clock, work_order, status)
    with pytest.raises(ConflictError):
        add_line(session, clock, advisor, work_order.id, part())
    with pytest.raises(ConflictError):
        update_line(session, advisor, line.id, part(price="1"))
    with pytest.raises(ConflictError):
        delete_line(session, advisor, line.id)
    assert session.scalar(select(func.count()).select_from(LineItem)) == 1


@pytest.mark.req("NFR-04")
def test_teknisyen_kalem_ekleyemez_ve_fiyatlayamaz(
    session, clock, tech, people, advisor, work_order
):
    assigned(session, clock, advisor, people, work_order)
    line = make_line(session, clock, work_order, "proposed")
    with pytest.raises(PermissionDeniedError):
        add_line(session, clock, tech, work_order.id, part())
    with pytest.raises(PermissionDeniedError):
        update_line(session, tech, line.id, part(price="1"))
    with pytest.raises(PermissionDeniedError):
        delete_line(session, tech, line.id)


def test_olmayan_kalem(session, advisor):
    with pytest.raises(NotFoundError):
        update_line(session, advisor, 999, part())
    with pytest.raises(NotFoundError):
        delete_line(session, advisor, 999)


# --- Atama ve plan (FR-06, BR-12) ---------------------------------------------


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    "needs_diagnosis, target", [(True, "diagnosis"), (False, "in_progress")]
)
def test_atama_acik_is_emrini_ilerletir(
    session, clock, advisor, people, work_order, needs_diagnosis, target
):
    promised = later(clock, hours=6)
    result = assign(
        session,
        clock,
        advisor,
        work_order.id,
        people["technician"].id,
        promised,
        needs_diagnosis,
    )
    assert result.status == target
    assert result.technician_id == people["technician"].id
    assert result.promised_at == promised
    last = work_order_view(session, clock, advisor, work_order.id).history[-1]
    assert (last.from_status, last.to_status) == ("open", target)
    assert last.staff_name == people["advisor"].full_name


@pytest.mark.req("NFR-07")
def test_ayni_atama_ikinci_kez_bir_sey_degistirmez(
    session, clock, advisor, people, work_order
):
    assigned(session, clock, advisor, people, work_order)
    before = history_count(session, work_order)
    assigned(session, clock, advisor, people, work_order)
    assert history_count(session, work_order) == before
    with pytest.raises(ConflictError):
        assigned(session, clock, advisor, people, work_order, needs_diagnosis=False)


@pytest.mark.req("FR-06")
def test_saat_dilimsiz_zaman_istanbul_saatidir(
    session, clock, advisor, people, work_order
):
    result = assign(
        session,
        clock,
        advisor,
        work_order.id,
        people["technician"].id,
        datetime(2026, 10, 22, 17, 30),
        True,
    )
    assert result.promised_at == datetime(2026, 10, 22, 14, 30, tzinfo=timezone.utc)


@pytest.mark.req("FR-06")
@pytest.mark.parametrize("offset, valid", [(-1, False), (0, False), (1, True)])
def test_soz_verilen_zaman_simdiden_sonra_olmali(
    session, clock, advisor, people, work_order, offset, valid
):
    promised = later(clock, seconds=offset)
    call = lambda: assign(  # noqa: E731
        session, clock, advisor, work_order.id, people["technician"].id, promised, True
    )
    if valid:
        assert call().promised_at == promised
    else:
        with pytest.raises(ValidationError) as error:
            call()
        assert error.value.field == "promised_at"


@pytest.mark.req("FR-06")
@pytest.mark.parametrize("who", ["advisor", "inactive", "missing"])
def test_yalniz_aktif_teknisyen_atanir(
    session, clock, advisor, people, work_order, who
):
    staff_id = {
        "advisor": people["advisor"].id,
        "inactive": make_staff(session, Role.TECHNICIAN, active=False).id,
        "missing": 999,
    }[who]
    with pytest.raises(ValidationError) as error:
        assign(
            session,
            clock,
            advisor,
            work_order.id,
            staff_id,
            later(clock, hours=1),
            True,
        )
    assert error.value.field == "technician_id"
    session.refresh(work_order)
    assert (work_order.status, work_order.technician_id) == ("open", None)


@pytest.mark.req("NFR-04")
def test_teknisyen_atama_yapamaz(session, clock, tech, people, work_order):
    with pytest.raises(PermissionDeniedError):
        assign(
            session,
            clock,
            tech,
            work_order.id,
            people["technician"].id,
            later(clock, hours=1),
            True,
        )


@pytest.mark.req("FR-06")
def test_plan_teknisyeni_ve_zamani_degistirir_durum_degismez(
    session, clock, advisor, people, work_order
):
    assigned(session, clock, advisor, people, work_order)
    other = make_staff(session, Role.TECHNICIAN)
    promised = later(clock, days=1)
    result = reschedule(session, clock, advisor, work_order.id, other.id, promised)
    assert (result.status, result.technician_id, result.promised_at) == (
        "diagnosis",
        other.id,
        promised,
    )


@pytest.mark.req("FR-06")
@pytest.mark.parametrize("status", [Status.OPEN, Status.DELIVERED, Status.CANCELLED])
def test_plan_acik_ve_kapanmis_is_emrinde_degismez(
    session, clock, advisor, people, work_order, status
):
    put_in(session, clock, work_order, status)
    with pytest.raises(ConflictError):
        reschedule(
            session,
            clock,
            advisor,
            work_order.id,
            people["technician"].id,
            later(clock, hours=1),
        )


@pytest.mark.req("BR-08")
def test_atanabilecek_personel_aktif_teknisyenlerdir(session, advisor, people):
    make_staff(session, Role.TECHNICIAN, active=False)
    assert [s.id for s in technicians(session, advisor)] == [people["technician"].id]


# --- Durum değiştirme (FR-07, BR-12) -----------------------------------------


@pytest.mark.req("FR-07")
def test_parca_bekliyor_ve_geri_gecmiste_gorunur(
    session, clock, advisor, people, work_order
):
    assigned(session, clock, advisor, people, work_order, needs_diagnosis=False)
    clock.advance(timedelta(minutes=5))
    change_status(session, clock, advisor, work_order.id, Status.AWAITING_PARTS)
    clock.advance(timedelta(minutes=5))
    change_status(session, clock, advisor, work_order.id, Status.IN_PROGRESS)
    steps = [
        (h.from_status, h.to_status, h.changed_at)
        for h in work_order_view(session, clock, advisor, work_order.id).history
    ]
    start = clock.now() - timedelta(minutes=10)
    assert steps == [
        ("open", "in_progress", start),
        ("in_progress", "awaiting_parts", start + timedelta(minutes=5)),
        ("awaiting_parts", "in_progress", start + timedelta(minutes=10)),
    ]


@pytest.mark.req("BR-12")
def test_iptal_gerekce_ister_ve_gecmise_yazar(session, clock, advisor, work_order):
    with pytest.raises(ValidationError):
        change_status(session, clock, advisor, work_order.id, Status.CANCELLED, " ")
    result = change_status(
        session, clock, advisor, work_order.id, Status.CANCELLED, REASON
    )
    assert (result.status, result.cancel_reason) == ("cancelled", REASON)
    last = work_order_view(session, clock, advisor, work_order.id).history[-1]
    assert last.reason == REASON


@pytest.mark.req("FR-07")
def test_acik_is_emri_dogrudan_teslim_edilemez(session, clock, advisor, work_order):
    with pytest.raises(ConflictError):
        change_status(session, clock, advisor, work_order.id, Status.DELIVERED)


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    "status, role, expected",
    [
        (Status.OPEN, "advisor", [Status.CANCELLED]),
        (Status.DIAGNOSIS, "advisor", [Status.CANCELLED]),
        (Status.DIAGNOSIS, "technician", [Status.IN_PROGRESS]),
        (Status.IN_PROGRESS, "manager", [Status.AWAITING_PARTS]),
        (Status.IN_PROGRESS, "technician", [Status.AWAITING_PARTS, Status.READY]),
        (Status.AWAITING_APPROVAL, "advisor", [Status.CANCELLED]),
        (Status.AWAITING_PARTS, "advisor", [Status.IN_PROGRESS]),
        (Status.READY, "advisor", []),
        (Status.DELIVERED, "advisor", []),
    ],
)
def test_detayda_personelin_yapabildigi_gecisler(
    session, clock, people, work_order, status, role, expected
):
    work_order.technician_id = people["technician"].id
    put_in(session, clock, work_order, status)
    view = job_view if role == "technician" else work_order_view
    assert view(session, clock, actor(people, role), work_order.id).transitions == (
        expected
    )


# --- Detay ve pano (FR-07, FR-08, BR-15) ---------------------------------------


@pytest.mark.req("NFR-04")
def test_teknisyen_baskasinin_is_emrini_goremez(session, clock, tech, work_order):
    with pytest.raises(PermissionDeniedError):
        job_view(session, clock, tech, work_order.id)


@pytest.mark.req("FR-10")
def test_fiyatli_detay_atanan_teknisyene_de_kapalidir(
    session, clock, advisor, tech, people, work_order
):
    assigned(session, clock, advisor, people, work_order)
    assert work_order_view(session, clock, advisor, work_order.id).lines_open
    with pytest.raises(PermissionDeniedError):
        work_order_view(session, clock, tech, work_order.id)
    assert job_view(session, clock, tech, work_order.id).work_order is work_order


def test_olmayan_is_emri(session, clock, advisor):
    with pytest.raises(NotFoundError):
        work_order_view(session, clock, advisor, 999)


def cards(session, clock, actor_):
    return {
        status: [card.work_order_id for card in column]
        for status, column in board(session, clock, actor_).items()
    }


@pytest.mark.req("FR-08")
def test_pano_kapanmamis_is_emirlerini_durum_kolonlarinda_gosterir(
    session, clock, advisor, people
):
    orders = {
        status: make_work_order(session, clock, people["advisor"]) for status in Status
    }
    for status, order in orders.items():
        put_in(session, clock, order, status)
    columns = cards(session, clock, advisor)
    assert list(columns) == [
        "open",
        "diagnosis",
        "awaiting_approval",
        "in_progress",
        "awaiting_parts",
        "ready",
    ]
    for status, ids in columns.items():
        assert ids == [orders[status].id]


@pytest.mark.req("FR-08")
def test_kolon_soz_verilen_zamana_gore_sirali_zamansiz_sonda(
    session, clock, advisor, people
):
    first, second, third = (
        make_work_order(session, clock, people["advisor"]) for _ in range(3)
    )
    first.promised_at = later(clock, hours=5)
    second.promised_at = later(clock, hours=2)
    session.flush()
    assert cards(session, clock, advisor)[Status.OPEN] == [
        second.id,
        first.id,
        third.id,
    ]


@pytest.mark.req("BR-15")
@pytest.mark.parametrize("offset, late", [(-1, True), (0, False), (1, False)])
def test_panoda_gecikti_siniri(session, clock, advisor, people, offset, late):
    order = make_work_order(session, clock, people["advisor"])
    order.promised_at = later(clock, seconds=offset)
    session.flush()
    (card,) = board(session, clock, advisor)[Status.OPEN]
    assert card.late is late
    assert work_order_view(session, clock, advisor, order.id).late is late


@pytest.mark.req("FR-08")
def test_kartta_plaka_arac_teknisyen_ve_zaman(
    session, clock, advisor, people, work_order
):
    assigned(session, clock, advisor, people, work_order)
    (card,) = board(session, clock, advisor)[Status.DIAGNOSIS]
    assert card.plate.startswith("34TST")
    assert (card.brand, card.model) == ("Deneme", "Model")
    assert card.technician_name == people["technician"].full_name
    assert card.promised_at == later(clock, hours=6)


@pytest.mark.req("NFR-04")
def test_teknisyen_panoyu_goremez(session, clock, tech):
    with pytest.raises(PermissionDeniedError):
        board(session, clock, tech)


@pytest.mark.req("BR-15")
def test_zaman_istanbul_saatiyle_okunur(session, clock, advisor, people, work_order):
    """Söz verilen zaman UTC saklanır; İstanbul saatine çevrilince girilen saattir."""
    promised = datetime(2026, 10, 22, 17, 0, tzinfo=ISTANBUL)
    assign(
        session, clock, advisor, work_order.id, people["technician"].id, promised, True
    )
    session.expire_all()
    stored = session.get(WorkOrder, work_order.id).promised_at
    assert stored.tzinfo == timezone.utc
    assert stored.astimezone(ISTANBUL).hour == 17
