"""Eş zamanlı iki istek: denetim ile yazma arasına başka istek giremez (NFR-07).

Servisler bir koşulu okur (iş emrinin durumu, kalemleri, teknisyeni) ve sonra
yazar. İkinci istek bu iki adımın arasında yazıp işlemini bitirirse ilk istek
eski bilgiyle yazar ve iş kuralı bozulur (BR-09, BR-10, BR-12, NFR-04).

`RaceClock`, ilk isteğin servis fonksiyonu saati okuduğunda ikinci isteği
başka bir iş parçacığında başlatır ve en çok `WAIT` saniye bekler. Saat,
denetimden sonra ve yazmadan önce okunur. Kişiler sentetiktir.
"""

import base64
import sys
import threading
from datetime import timedelta

import pytest
from factories import make_line, make_staff, make_work_order
from fastapi.testclient import TestClient
from sqlalchemy import select
from test_api_workorders import PART, PAROLA_OZETI, REASON, client_for, staff_id
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_approvals import signature_png

from servisflow.api.app import build_app
from servisflow.repository.models import Approval, LineItem, Staff, WorkOrder
from servisflow.services.access import Role

WAIT = 0.5  # saniye; ikinci istek bu sürede biterse yarış olmuştur


class RaceClock:
    """Sabit saat. `arm` ile kurulunca, adı verilen fonksiyon saati ilk
    okuduğunda `interleave` çalışır; sonra saat her zamanki gibi döner."""

    def __init__(self, inner):
        self.inner = inner
        self._armed = None

    def arm(self, caller, interleave):
        self._armed = (caller, interleave)

    def now(self):
        armed = self._armed
        if armed and sys._getframe(1).f_code.co_name == armed[0]:
            self._armed = None
            armed[1]()
        return self.inner.now()


@pytest.fixture
def race_clock(clock):
    return RaceClock(clock)


def race(clock, caller, first, second):
    """`first` isteği `caller` içinde saati okurken `second` isteği başlar.

    İki yanıtı ve bitiş sırasını döndürür. Sıra `["first", "second"]` ise
    ikinci istek ilkinin işlemi bitene kadar beklemiştir.
    """
    responses, finished = {}, []

    def send(name, request):
        responses[name] = request()
        finished.append(name)

    other = threading.Thread(target=send, args=("second", second))
    clock.arm(caller, lambda: (other.start(), other.join(WAIT)))
    send("first", first)
    other.join(timeout=30)
    return responses["first"], responses["second"], finished


@pytest.fixture
def desk(factory, race_clock):  # noqa: F811
    return client_for(factory, race_clock, "danisman")


@pytest.fixture
def desk2(factory, race_clock):  # noqa: F811
    return client_for(factory, race_clock, "yonetici")


@pytest.fixture
def tech(factory, race_clock):  # noqa: F811
    return client_for(factory, race_clock, "usta")


@pytest.fixture
def order_id(factory, race_clock):  # noqa: F811
    with factory.begin() as session:
        advisor = session.query(Staff).filter_by(username="danisman").one()
        return make_work_order(session, race_clock, advisor).id


def plan(factory, clock, hours=6, username="usta", needs_diagnosis=True):  # noqa: F811
    return {
        "technician_id": staff_id(factory, username),
        "promised_at": (clock.now() + timedelta(hours=hours)).isoformat(),
        "needs_diagnosis": needs_diagnosis,
    }


def state(factory, work_order_id):  # noqa: F811
    with factory() as session:
        work_order = session.get(WorkOrder, work_order_id)
        lines = session.scalars(
            select(LineItem.approval_status).where(
                LineItem.work_order_id == work_order_id
            )
        ).all()
        return work_order.status, work_order.technician_id, list(lines)


@pytest.mark.req("BR-09")
def test_atama_ile_kalem_ekleme_yarisinda_kalem_dogru_onay_durumunu_alir(
    factory, race_clock, desk, desk2, order_id  # noqa: F811
):
    """Açık iş emrine kalem eklenirken başka danışman teknisyen atar. Atama
    önce biterse kalem Teşhis'teki iş emrine eklenir ve önerildi başlamalıdır."""
    path = f"/api/work-orders/{order_id}"
    first, second, finished = race(
        race_clock,
        "add_line",
        lambda: desk.post(f"{path}/lines", json=PART),
        lambda: desk2.post(f"{path}/assign", json=plan(factory, race_clock)),
    )
    assert (first.status_code, second.status_code) == (201, 200)
    expected = "approved" if finished == ["first", "second"] else "proposed"
    assert state(factory, order_id) == (
        "diagnosis",
        staff_id(factory, "usta"),
        [expected],
    )


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("first_is", ["add_line", "transition"])
def test_kalem_ekleme_ile_isler_bitti_yarisinda_onerilen_kalem_kalmaz(
    factory, race_clock, desk, tech, order_id, first_is  # noqa: F811
):
    """İşlemde'deki iş emrine önerilen kalem eklenirken teknisyen "İşler
    bitti" der. Teslime hazır iş emrinde önerilen kalem kalmamalıdır: orada
    karara bağlanamaz ve silinemez (BR-10, BR-12)."""
    path = f"/api/work-orders/{order_id}"
    body = plan(factory, race_clock, needs_diagnosis=False)
    assert desk.post(f"{path}/assign", json=body).status_code == 200
    add = lambda: desk.post(f"{path}/lines", json=PART)  # noqa: E731
    ready = lambda: tech.post(  # noqa: E731
        f"/api/my-jobs/{order_id}/transitions", json={"to_status": "ready"}
    )
    requests = (add, ready) if first_is == "add_line" else (ready, add)
    race(race_clock, first_is, *requests)
    status, _, lines = state(factory, order_id)
    assert not (status == "ready" and "proposed" in lines), (status, lines)


@pytest.mark.req("NFR-04")
def test_plan_degisirken_eski_teknisyen_isi_bitiremez(
    factory, race_clock, desk, tech, order_id  # noqa: F811
):
    """Teknisyen "İşler bitti" derken danışman işi başka teknisyene verir.
    Yeni plan önce biterse eski teknisyenin geçişi reddedilmelidir."""
    with factory.begin() as session:
        make_staff(session, Role.TECHNICIAN, password_hash=PAROLA_OZETI).username = (
            "usta2"
        )
    path = f"/api/work-orders/{order_id}"
    body = plan(factory, race_clock, needs_diagnosis=False)
    assert desk.post(f"{path}/assign", json=body).status_code == 200
    replan = plan(factory, race_clock, hours=9, username="usta2")
    del replan["needs_diagnosis"]
    first, second, finished = race(
        race_clock,
        "transition",
        lambda: tech.post(
            f"/api/my-jobs/{order_id}/transitions", json={"to_status": "ready"}
        ),
        lambda: desk.put(f"{path}/schedule", json=replan),
    )
    assert second.status_code == 200
    expected = 200 if finished == ["first", "second"] else 403
    assert first.status_code == expected, finished


@pytest.mark.req("FR-06")
def test_ayni_anda_iki_atamadan_biri_kazanir_digeri_cakisma_alir(
    factory, race_clock, desk, desk2, order_id  # noqa: F811
):
    """İki danışman aynı Açık iş emrine farklı plan atar. Biri kazanır;
    diğeri sessizce üzerine yazmaz, çakışma (409) alır."""
    with factory.begin() as session:
        make_staff(session, Role.TECHNICIAN, password_hash=PAROLA_OZETI).username = (
            "usta2"
        )
    path = f"/api/work-orders/{order_id}/assign"
    first, second, finished = race(
        race_clock,
        "_promised",
        lambda: desk.post(path, json=plan(factory, race_clock, 9, "usta2")),
        lambda: desk2.post(path, json=plan(factory, race_clock, 6, "usta")),
    )
    codes = {"first": first.status_code, "second": second.status_code}
    winner = finished[0]
    assert (codes[winner], codes[finished[1]]) == (200, 409), (finished, codes)
    expected = staff_id(factory, "usta2" if winner == "first" else "usta")
    assert state(factory, order_id)[1] == expected


@pytest.mark.req("BR-12")
def test_iptal_edilen_is_emrinin_plani_degismez(
    factory, race_clock, desk, desk2, order_id  # noqa: F811
):
    """Danışman planı değiştirirken başka danışman iş emrini iptal eder.
    İptal önce biterse plan değişikliği reddedilmeli, iş emri değişmemelidir."""
    path = f"/api/work-orders/{order_id}"
    assert (
        desk.post(f"{path}/assign", json=plan(factory, race_clock)).status_code == 200
    )
    replan = plan(factory, race_clock, hours=9)
    del replan["needs_diagnosis"]
    first, second, finished = race(
        race_clock,
        "_promised",
        lambda: desk.put(f"{path}/schedule", json=replan),
        lambda: desk2.post(
            f"{path}/transitions", json={"to_status": "cancelled", "reason": REASON}
        ),
    )
    assert second.status_code == 200
    expected = 200 if finished == ["first", "second"] else 409
    assert first.status_code == expected, finished


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("first_is", ["propose_line", "transition"])
def test_teknisyenin_onerisi_ile_isler_bitti_yarisinda_onerilen_kalem_kalmaz(
    factory, race_clock, desk, tech, order_id, first_is  # noqa: F811
):
    """Teknisyen bir sekmede bulguya kalem önerirken öbür sekmede "İşler
    bitti" der (UC-05 5b). Teslime hazır iş emrinde önerilen kalem kalmamalıdır."""
    body = plan(factory, race_clock, needs_diagnosis=False)
    path = f"/api/work-orders/{order_id}"
    assert desk.post(f"{path}/assign", json=body).status_code == 200
    created = tech.post(f"{path}/findings", data={"color": "ok"})
    (finding,) = created.json()["findings"]
    propose = lambda: tech.post(  # noqa: E731
        f"/api/findings/{finding['id']}/lines",
        json={"kind": "labor", "description": "Disk tornalama", "quantity": "1"},
    )
    ready = lambda: tech.post(  # noqa: E731
        f"/api/my-jobs/{order_id}/transitions", json={"to_status": "ready"}
    )
    requests = (propose, ready) if first_is == "propose_line" else (ready, propose)
    _, _, finished = race(race_clock, first_is, *requests)
    assert finished == ["first", "second"]
    status, _, lines = state(factory, order_id)
    assert not (status == "ready" and "proposed" in lines), (status, lines)


# --- Ek iş onayı: biçimsel modelin D3 ve D4 hata yolları (UC-06) ---------------


@pytest.fixture
def customer(factory, race_clock, desk):  # noqa: F811
    """Oturumsuz müşteri tarayıcısı (ADR-011); sunucunun link anahtarı aynıdır."""
    return TestClient(
        build_app(factory, race_clock, None, link_key=desk.app.state.link_key),
        base_url="https://testserver",
    )


@pytest.fixture
def awaiting(factory, race_clock, desk, order_id):  # noqa: F811
    """Onay bekliyor'da iş emri: fiyatlı iki önerilen kalem ve müşteri linki."""
    path = f"/api/work-orders/{order_id}"
    assert desk.post(f"{path}/assign", json=plan(factory, race_clock)).is_success
    with factory.begin() as session:
        work_order = session.get(WorkOrder, order_id)
        lines = [make_line(session, race_clock, work_order).id for _ in range(2)]
    response = desk.post(f"{path}/approval-request")
    assert response.status_code == 200
    token = response.json()["url"].rsplit("/", 1)[1]
    offer = response.json()["work_order"]["offer_round"]
    return {"path": path, "token": token, "lines": lines, "offer_round": offer}


def _decisions(lines, decision):
    return [{"line_id": line, "decision": decision} for line in lines]


def _link_decision(customer, awaiting, decision):
    body = {
        "decisions": _decisions(awaiting["lines"], decision),
        "offer_round": awaiting["offer_round"],
        "approver_name": "Deneme Müşteri",
        "declaration_accepted": True,
        "signature_png_base64": base64.b64encode(signature_png()).decode(),
    }
    return customer.post(f"/api/public/links/{awaiting['token']}/decision", json=body)


def _phone_decision(desk, awaiting, decision):
    body = {
        "decisions": _decisions(awaiting["lines"], decision),
        "offer_round": awaiting["offer_round"],
        "approver_name": "Deneme Müşteri",
    }
    return desk.post(f"{awaiting['path']}/phone-decision", json=body)


def _recorded(factory, order_id):  # noqa: F811
    with factory() as session:
        channels = session.scalars(
            select(Approval.channel).where(Approval.work_order_id == order_id)
        ).all()
    return list(channels), state(factory, order_id)[2]


@pytest.mark.req("NFR-07")
def test_linkten_onaydan_sonra_telefon_karari_kaydedilmez(
    factory, race_clock, desk, customer, awaiting, order_id  # noqa: F811
):
    """D4: araç sahibi linkte Onayla derken danışman telefondaki "Şimdilik
    değil" kararını girer. Telefon isteği link isteğinin denetimi ile yazması
    arasında başlar; yalnız linkin kararı kaydedilir."""
    first, second, finished = race(
        race_clock,
        "_decide",
        lambda: _link_decision(customer, awaiting, "approved"),
        lambda: _phone_decision(desk, awaiting, "deferred"),
    )
    assert finished == ["first", "second"]
    assert (first.status_code, second.status_code) == (200, 409)
    assert _recorded(factory, order_id) == (["link"], ["approved", "approved"])


@pytest.mark.req("BR-10")
def test_telefon_kararindan_sonra_link_karari_degistirmez(
    factory, race_clock, desk, customer, awaiting, order_id  # noqa: F811
):
    """D3: danışman telefondaki Onayla kararını girerken araç sahibi linkte
    "Şimdilik değil" der. Kalemler onaylandı kalır; link kararı reddedilir."""
    first, second, finished = race(
        race_clock,
        "_decide",
        lambda: _phone_decision(desk, awaiting, "approved"),
        lambda: _link_decision(customer, awaiting, "deferred"),
    )
    assert finished == ["first", "second"]
    assert (first.status_code, second.status_code) == (200, 409)
    assert _recorded(factory, order_id) == (["phone"], ["approved", "approved"])


@pytest.mark.req("NFR-07")
def test_ayni_karar_iki_sekmeden_bir_kez_yazilir(
    factory, race_clock, customer, awaiting, order_id  # noqa: F811
):
    """UC-06 6a: iki sekmeden aynı gönderim; ikincisi "Kararınız alındı"."""
    first, second, _ = race(
        race_clock,
        "_decide",
        lambda: _link_decision(customer, awaiting, "approved"),
        lambda: _link_decision(customer, awaiting, "approved"),
    )
    outcomes = [first.json()["outcome"], second.json()["outcome"]]
    assert outcomes == ["recorded", "already_recorded"]
    assert _recorded(factory, order_id) == (["link"], ["approved", "approved"])


@pytest.mark.req("BR-12")
def test_karar_ile_iptal_yarisinda_onaylanan_is_emri_iptal_edilmez(
    factory, race_clock, desk2, customer, awaiting, order_id  # noqa: F811
):
    """Araç sahibi karar gönderirken danışman iş emrini iptal eder. Karar
    önce biter; onaylı kalem olan iş emri iptal edilemez (BR-12)."""
    cancel = {"to_status": "cancelled", "reason": REASON}
    first, second, finished = race(
        race_clock,
        "_decide",
        lambda: _link_decision(customer, awaiting, "approved"),
        lambda: desk2.post(f"{awaiting['path']}/transitions", json=cancel),
    )
    assert finished == ["first", "second"]
    assert (first.status_code, second.status_code) == (200, 409)
    status, _, lines = state(factory, order_id)
    assert (status, lines) == ("in_progress", ["approved", "approved"])
