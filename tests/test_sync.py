"""Teknisyen kuyruğunun sunucu tarafı (UC-14; FR-27, FR-28; BR-23, BR-24;
KT-5, KT-5a; ADR-019).

ADR-019'un adlandırdığı testler biçimsel modelin kurallarını zorlar:
Ç1 tek etki, Ç2 sunucu kaydı, Ç3 reddedilen anahtar başarı almaz, Ç4 durum
geçişi öğe değildir, Ç5 eski atamanın öğesi düşmez, Ç6 sayaç yalnız atanan
teknisyende ve izin veren durumda çalışır. Saat 22.10.2026 10:00 İstanbul;
veriler sentetiktir.
"""

import uuid
from datetime import timedelta

import pytest
from factories import make_line, make_staff, make_work_order
from sqlalchemy import func, select
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_findings import jpeg, put_in

from servisflow.repository.codes import (
    ApprovalStatus,
    Role,
    Status,
    SyncKind,
    SyncReason,
    SyncResult,
)
from servisflow.repository.models import Finding, Staff, TimeEntry
from servisflow.services import sync, workorders
from servisflow.services.access import Actor
from servisflow.services.errors import ConflictError
from servisflow.services.sync import SyncInput
from servisflow.services.workflow import transition

pytestmark = pytest.mark.req("BR-23")


class Shop:
    """Teşhis'te, teknisyen A'ya atanmış iş emri (atama kimliği 1)."""

    def __init__(self, session, clock):
        self.session, self.clock = session, clock
        advisor = make_staff(session, Role.ADVISOR)
        self.advisor = Actor(advisor.id, Role.ADVISOR)
        self.tech_a = make_staff(session, Role.TECHNICIAN)
        self.tech_b = make_staff(session, Role.TECHNICIAN)
        self.a = Actor(self.tech_a.id, Role.TECHNICIAN)
        self.b = Actor(self.tech_b.id, Role.TECHNICIAN)
        self.order = make_work_order(session, clock, advisor)
        self.assign(self.tech_a, needs_diagnosis=True)
        self.sequence = 0

    def assign(self, tech, needs_diagnosis=True):
        promised = self.clock.now() + timedelta(hours=4)
        if self.order.status == Status.OPEN:
            workorders.assign(
                self.session,
                self.clock,
                self.advisor,
                self.order.id,
                tech.id,
                promised,
                needs_diagnosis,
            )
        else:
            workorders.reschedule(
                self.session, self.clock, self.advisor, self.order.id, tech.id, promised
            )
        self.session.refresh(self.order)

    def item(self, kind=SyncKind.FINDING, actor=None, key=None, **changes):
        self.sequence += 1
        values = {
            "key": key or str(uuid.uuid4()),
            "kind": kind,
            "work_order_id": self.order.id,
            "assignment_id": self.order.assignment_id,
            "sequence": self.sequence,
            "client_time": self.clock.now(),
            "color": "ok",
            "note": None,
            "photos": (),
        }
        return SyncInput(**(values | changes))

    def apply(self, item, actor=None):
        return sync.apply_item(self.session, self.clock, actor or self.a, item)

    def count(self, model, *where):
        return self.session.scalar(
            select(func.count()).select_from(model).where(*where)
        )

    def status(self, to):
        """Test hazırlığı: durumu doğrudan koyar (sunucunun kaydı)."""
        put_in(self.session, self.order, to)
        self.session.refresh(self.order)


@pytest.fixture
def shop(session, clock):
    return Shop(session, clock)


# --- ADR-019 kuralları ---


@pytest.mark.req("NFR-15")
def test_apply_item_same_key_twice_one_effect(shop):
    """Ç1 (KT-5 sütun 1): aynı anahtar ikinci kez gelince yeni etki yok."""
    item = shop.item(color="urgent", note="Balata 2 mm", photos=(jpeg(),))
    first = shop.apply(item)
    again = shop.apply(item)
    assert (first.result, again.result) == (SyncResult.SAVED, SyncResult.SAVED)
    assert shop.count(Finding) == 1


def test_apply_item_rejected_key_resent_is_not_success(shop):
    """Ç3: reddedilen anahtar yeniden gelince yeniden değerlendirilir; durum
    değişmediyse yine red, "kaydedildi" değil."""
    item = shop.item(color="urgent", note=None, photos=())  # KT-2: not yok
    first = shop.apply(item)
    again = shop.apply(item)
    assert (first.result, first.reason) == (SyncResult.REJECTED, SyncReason.RULE)
    assert (again.result, again.reason) == (SyncResult.REJECTED, SyncReason.RULE)
    assert shop.count(Finding) == 0
    fixed = shop.item(key=item.key, color="ok")
    assert shop.apply(fixed).result == SyncResult.SAVED


def test_apply_item_uses_server_state_not_client_view(shop):
    """Ç2 (KT-5 sütun 3): telefon iş emrini Teşhis'te görse de sunucudaki
    durum yazılır."""
    item = shop.item(kind=SyncKind.FINDING)  # telefon Teşhis'te gördü
    shop.status(Status.IN_PROGRESS)
    shop.status(Status.READY)
    outcome = shop.apply(item)
    assert (outcome.result, outcome.reason) == (SyncResult.REJECTED, SyncReason.STATUS)
    assert "Teslime hazır" in outcome.message
    assert shop.count(Finding) == 0


def test_apply_item_from_previous_assignment_rejected(shop):
    """Ç5 (KT-5 sütun 2): iş B'ye geçip A'ya dönse de eski atamanın öğesi
    reddedilir."""
    old = shop.item()
    shop.assign(shop.tech_b)
    shop.assign(shop.tech_a)
    outcome = shop.apply(old)
    assert (outcome.result, outcome.reason) == (
        SyncResult.REJECTED,
        SyncReason.REASSIGNED,
    )
    retried = shop.item(key=old.key)  # "Yeniden dene": güncel atama kimliği
    assert shop.apply(retried).result == SyncResult.SAVED


def test_reassign_and_cancel_pause_running_timer(shop):
    """Ç6, BR-24: başka teknisyene geçiş ve iptal çalışan sayacı sunucu
    zamanıyla duraklatır."""
    assert shop.apply(shop.item(SyncKind.TIMER_START)).result == SyncResult.SAVED
    shop.clock.advance(timedelta(minutes=10))
    shop.assign(shop.tech_b)
    entry = shop.session.scalars(select(TimeEntry)).one()
    assert entry.ended_at == shop.clock.now()
    start_b = shop.item(SyncKind.TIMER_START)
    assert shop.apply(start_b, shop.b).result == SyncResult.SAVED
    shop.clock.advance(timedelta(minutes=5))
    transition(
        shop.session,
        shop.clock,
        shop.advisor,
        shop.order.id,
        Status.CANCELLED,
        "Müşteri vazgeçti",
    )
    assert shop.count(TimeEntry, TimeEntry.ended_at.is_(None)) == 0


def test_sync_item_kind_has_no_status_change():
    """Ç4: durum geçişi kuyruğa girmez."""
    assert set(SyncKind) == {"finding", "timer_start", "timer_pause", "done"}
    assert not any(kind in {s.value for s in Status} for kind in SyncKind)


# --- KT-5 ve KT-5a ---


@pytest.mark.req("KT-5")
def test_kt5_sutun_2_baska_teknisyenin_isi(shop):
    outcome = shop.apply(shop.item(), shop.b)
    assert outcome.reason == SyncReason.REASSIGNED


@pytest.mark.req("KT-5")
def test_kt5_sutun_5_kaydedilir_ve_bulgu_maddesiz(shop):
    outcome = shop.apply(
        shop.item(color="soon", note="Lastik aşınmış", photos=(jpeg(),))
    )
    assert outcome.result == SyncResult.SAVED and outcome.reason is None
    assert shop.count(Finding) == 1


@pytest.mark.req("BR-24")
def test_yeni_sayac_calisan_sayaci_duraklatir_ve_sure_toplanir(shop, session, clock):
    other = make_work_order(session, clock)
    shop.apply(shop.item(SyncKind.TIMER_START))
    clock.advance(timedelta(minutes=20))
    shop.apply(shop.item(SyncKind.TIMER_PAUSE))
    view = sync.timer_view(session, clock, shop.order.id, shop.tech_a.id)
    assert (view.running_since, view.seconds) == (None, 1200)
    shop.apply(shop.item(SyncKind.TIMER_START))
    # Başka iş emrine atanınca orada başlayan sayaç ilkini durdurur.
    other_shop = Shop.__new__(Shop)
    other_shop.__dict__.update(vars(shop), order=other)
    other_shop.assign(shop.tech_a)
    clock.advance(timedelta(minutes=5))
    assert other_shop.apply(other_shop.item(SyncKind.TIMER_START)).result == "saved"
    assert shop.count(TimeEntry, TimeEntry.ended_at.is_(None)) == 1
    view = sync.timer_view(session, clock, shop.order.id, shop.tech_a.id)
    assert (view.running_since, view.seconds) == (None, 1500)


def test_duraklatma_her_durumda_kabul_baslatma_degil(shop):
    shop.status(Status.IN_PROGRESS)
    shop.status(Status.READY)
    assert shop.apply(shop.item(SyncKind.TIMER_PAUSE)).result == SyncResult.SAVED
    outcome = shop.apply(shop.item(SyncKind.TIMER_START))
    assert outcome.reason == SyncReason.STATUS


def test_eski_sira_numarali_sayac_ogesi_reddedilir(shop):
    late_start = shop.item(SyncKind.TIMER_START)
    shop.apply(shop.item(SyncKind.TIMER_START))
    shop.apply(shop.item(SyncKind.TIMER_PAUSE))
    outcome = shop.apply(late_start)
    assert (outcome.reason, outcome.message) == (SyncReason.RULE, sync.STALE_TIMER)
    assert shop.count(TimeEntry, TimeEntry.ended_at.is_(None)) == 0


@pytest.mark.parametrize("delta", [timedelta(hours=1), -timedelta(days=30)])
def test_gelecekteki_ya_da_acilistan_onceki_saat_reddedilir(shop, delta):
    outcome = shop.apply(
        shop.item(SyncKind.TIMER_START, client_time=shop.clock.now() + delta)
    )
    assert (outcome.reason, outcome.message) == (SyncReason.RULE, sync.TIME_INVALID)


@pytest.mark.req("FR-27")
def test_yapildi_yalniz_islemde_ve_onayli_kalemde(shop, session, clock):
    approved = make_line(session, clock, shop.order, ApprovalStatus.APPROVED)
    proposed = make_line(session, clock, shop.order)
    early = shop.apply(shop.item(SyncKind.DONE, line_id=approved.id))
    assert early.reason == SyncReason.STATUS  # Teşhis'te yapılmaz
    shop.status(Status.IN_PROGRESS)
    assert (
        shop.apply(shop.item(SyncKind.DONE, line_id=proposed.id)).reason
        == SyncReason.RULE
    )
    assert shop.apply(shop.item(SyncKind.DONE, line_id=approved.id)).result == "saved"
    session.refresh(approved)
    assert approved.done_at == clock.now() and approved.done_by_id == shop.tech_a.id


def test_baska_personelin_anahtari_kullanilamaz(shop):
    item = shop.item()
    shop.apply(item)
    shop.assign(shop.tech_b)
    with pytest.raises(ConflictError):
        shop.apply(shop.item(key=item.key), shop.b)


# --- API ---


def test_api_ogesi_ve_is_yaniti(factory, clock):  # noqa: F811
    with factory.begin() as session:
        advisor = session.query(Staff).filter_by(username="danisman").one()
        tech = session.query(Staff).filter_by(username="usta").one()
        order = make_work_order(session, clock, advisor)
        workorders.assign(
            session,
            clock,
            Actor(advisor.id, Role.ADVISOR),
            order.id,
            tech.id,
            clock.now() + timedelta(hours=3),
            True,
        )
        order_id = order.id
    technician = client_for(factory, clock, "usta")
    job = technician.get(f"/api/my-jobs/{order_id}").json()
    assert (job["assignment_id"], job["timer_running_since"], job["timer_seconds"]) == (
        1,
        None,
        0,
    )
    form = {
        "key": str(uuid.uuid4()),
        "kind": "timer_start",
        "work_order_id": str(order_id),
        "assignment_id": "1",
        "sequence": "1",
        "client_time": clock.now().isoformat(),
    }
    first = technician.post("/api/sync-items", data=form)
    again = technician.post("/api/sync-items", data=form)
    assert first.status_code == again.status_code == 200
    assert first.json() == {
        "key": form["key"],
        "result": "saved",
        "reason": None,
        "message": None,
    }
    job = technician.get(f"/api/my-jobs/{order_id}").json()
    assert job["timer_running_since"] is not None
    stale = technician.post(
        "/api/sync-items", data=form | {"key": str(uuid.uuid4()), "assignment_id": "0"}
    )
    assert stale.json()["reason"] == "reassigned"
    # Ç4: durum geçişi bir öğe türü değildir; sunucu öğeyi kabul etmez.
    transition_item = technician.post(
        "/api/sync-items",
        data=form | {"key": str(uuid.uuid4()), "kind": "in_progress"},
    )
    assert transition_item.status_code == 400
