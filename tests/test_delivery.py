"""Teslim ve kapanış servisi (UC-07; FR-14, FR-15, FR-19, FR-32; BR-03, BR-14,
BR-22, BR-26; KT-3).

KT-3'ün her sütunu bir test satırıdır; red satırları eksik maddeleri KT-3
sırasıyla taşır. Kişiler, plakalar ve numaralar sentetiktir.
"""

from datetime import date, timedelta

import pytest
from factories import make_line, make_staff, make_work_order
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import DatabaseError
from test_approvals import KEY, Shop, _status, signature_png

from servisflow.repository.models import (
    LineItem,
    OdometerReading,
    ServiceSlip,
    Signature,
    StatusChange,
    WorkOrder,
)
from servisflow.services import approvals, delivery, vehicles
from servisflow.services.access import Actor, Role
from servisflow.services.delivery import ChecklistItem, ClosingIncomplete, Handover
from servisflow.services.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)

KM_IN = 84_200  # factories.make_work_order
READY, NO_PROPOSED, KM_OUT, RECEIVER = (
    ChecklistItem.READY,
    ChecklistItem.NO_PROPOSED,
    ChecklistItem.KM_OUT,
    ChecklistItem.RECEIVER,
)


def handover(**changes) -> Handover:
    values = {
        "km_out": KM_IN + 70,
        "received_by_name": "Deneme Teslim Alan",
        "declaration_accepted": True,
        "signature": signature_png(),
        "next_service_km": None,
        "next_service_date": None,
    }
    return Handover(**(values | changes))


class Ready:
    """Teslime hazır bir iş emri: kabulde onaylı işçilik (0,33 sa × 1.001 TL,
    BR-03 örneği), linkten onaylı parça (2.400 TL) ve ertelenen arka balata."""

    def __init__(self, session, clock):
        self.session, self.clock = session, clock
        self.advisor = make_staff(session, Role.ADVISOR)
        self.tech = make_staff(session, Role.TECHNICIAN)
        self.actor = Actor(self.advisor.id, Role.ADVISOR)
        self.order = make_work_order(session, clock, self.advisor, self.tech)
        self.labor = make_line(session, clock, self.order, "approved")
        self.labor.kind, self.labor.unit = "labor", "saat"
        self.labor.quantity_x100, self.labor.unit_price_kurus = 33, 100_100
        self.labor.approval_channel = "in_person"
        self.part = make_line(session, clock, self.order, "approved")
        self.rear = make_line(session, clock, self.order, "deferred")
        self.rear.description = "Arka balata takımı"
        session.flush()
        _status(session, self.order, "ready")

    def close(self, **changes):
        return delivery.close_work_order(
            self.session, self.clock, self.actor, self.order.id, handover(**changes)
        )

    def status(self):
        self.session.expire_all()
        return self.session.get(WorkOrder, self.order.id).status

    def count(self, model, *where):
        return self.session.scalar(
            select(func.count()).select_from(model).where(*where)
        )


@pytest.fixture
def ready(session, clock):
    return Ready(session, clock)


# --- KT-3: kapanış kontrol listesi (BR-14) ------------------------------------


@pytest.mark.req("BR-14")
@pytest.mark.req("FR-14")
def test_kt3_sutun_1_her_madde_tamamsa_kapanir_ve_fis_uretilir(ready):
    slip = ready.close()
    assert ready.status() == "delivered"
    assert ready.count(ServiceSlip) == 1
    assert slip.km_out == KM_IN + 70
    assert slip.received_by_name == "Deneme Teslim Alan"
    assert slip.delivered_at == ready.clock.now()


def _proposed(ready):
    make_line(ready.session, ready.clock, ready.order)


def _km_below(ready):
    return {"km_out": KM_IN - 1}


KT3_REFUSALS = [
    # (KT-3 sütunu, iş emrinin durumu, kurulum, teslim girdisi, eksik maddeler)
    pytest.param("in_progress", None, {}, (READY,), id="sutun-2-durum"),
    pytest.param("awaiting_parts", None, {}, (READY,), id="sutun-2-parca"),
    pytest.param("ready", _proposed, {}, (NO_PROPOSED,), id="sutun-3-oneri"),
    pytest.param("ready", None, {"km_out": KM_IN - 1}, (KM_OUT,), id="sutun-4-km"),
    pytest.param("ready", None, {"km_out": None}, (KM_OUT,), id="sutun-4-km-yok"),
    pytest.param(
        "ready", None, {"received_by_name": "  "}, (RECEIVER,), id="sutun-5-ad"
    ),
    pytest.param(
        "ready",
        None,
        {"declaration_accepted": False},
        (RECEIVER,),
        id="sutun-5-beyan",
    ),
    pytest.param("ready", None, {"signature": None}, (RECEIVER,), id="sutun-5-imza"),
    pytest.param("ready", None, {"signature": b""}, (RECEIVER,), id="sutun-5-bos"),
]


@pytest.mark.req("BR-14")
@pytest.mark.parametrize("status, setup, changes, missing", KT3_REFUSALS)
def test_kt3_red_sutunlari_eksik_maddeyi_soyler_ve_hicbir_sey_yazmaz(
    ready, status, setup, changes, missing
):
    _status(ready.session, ready.order, status)
    if setup:
        setup(ready)
    with pytest.raises(ClosingIncomplete) as refused:
        ready.close(**changes)
    assert refused.value.missing == missing
    assert ready.status() == status
    assert ready.count(ServiceSlip) == 0
    assert ready.count(Signature) == 0


@pytest.mark.req("BR-14")
def test_kt3_butun_maddeler_eksikse_hepsi_kt3_sirasiyla_soylenir(ready):
    _status(ready.session, ready.order, "in_progress")
    make_line(ready.session, ready.clock, ready.order)
    with pytest.raises(ClosingIncomplete) as refused:
        ready.close(km_out=None, received_by_name="", signature=None)
    assert refused.value.missing == (READY, NO_PROPOSED, KM_OUT, RECEIVER)
    assert isinstance(refused.value, ValidationError)


@pytest.mark.req("BR-14")
@pytest.mark.parametrize(
    "km_out, closes",
    [(KM_IN - 1, False), (KM_IN, True), (KM_IN + 1, True)],
    ids=["giris-1", "giris", "giris+1"],
)
def test_cikis_km_siniri_giris_km(ready, km_out, closes):
    if closes:
        assert ready.close(km_out=km_out).km_out == km_out
    else:
        with pytest.raises(ClosingIncomplete):
            ready.close(km_out=km_out)


@pytest.mark.req("BR-14")
@pytest.mark.parametrize("km_out", [-1, 2_000_001])
def test_aralik_disi_cikis_km_alan_hatasi_alir(ready, km_out):
    with pytest.raises(ValidationError) as refused:
        ready.close(km_out=km_out)
    assert refused.value.field == "km_out"
    assert ready.status() == "ready"


@pytest.mark.req("BR-22")
@pytest.mark.parametrize("name", ["Ad​Soyad", "x" * 101, "Ad\x00"])
def test_teslim_alanin_adi_metin_denetiminden_gecer(ready, name):
    with pytest.raises(ValidationError) as refused:
        ready.close(received_by_name=name)
    assert refused.value.field == "received_by_name"
    assert ready.count(ServiceSlip) == 0


@pytest.mark.req("FR-19")
def test_tek_dokunus_imza_kapatmaz(ready):
    with pytest.raises(ValidationError):
        ready.close(signature=signature_png(blank=True))
    assert ready.status() == "ready"


@pytest.mark.req("BR-14")
def test_teslim_edilmis_is_emri_ikinci_kez_kapanmaz(ready):
    ready.close()
    with pytest.raises(ConflictError):
        ready.close(km_out=KM_IN + 90)
    assert ready.count(ServiceSlip) == 1
    assert ready.count(Signature) == 1


@pytest.mark.req("BR-14")
def test_teknisyen_kapatamaz(ready):
    with pytest.raises(PermissionDeniedError):
        delivery.close_work_order(
            ready.session,
            ready.clock,
            Actor(ready.tech.id, Role.TECHNICIAN),
            ready.order.id,
            handover(),
        )


def test_bilinmeyen_is_emri(ready):
    with pytest.raises(NotFoundError):
        delivery.close_work_order(
            ready.session, ready.clock, ready.actor, 999_999, handover()
        )


# --- Sonraki bakım (BR-26, FR-32) ---------------------------------------------


@pytest.mark.req("BR-26")
@pytest.mark.parametrize(
    "offset, accepted", [(-1, False), (0, False), (1, True)], ids=["az", "esit", "+1"]
)
def test_sonraki_bakim_km_cikis_kmden_buyuk(ready, offset, accepted):
    next_km = KM_IN + 70 + offset
    if accepted:
        assert ready.close(next_service_km=next_km).next_service_km == next_km
        return
    with pytest.raises(ValidationError) as refused:
        ready.close(next_service_km=next_km)
    assert refused.value.field == "next_service_km"
    assert ready.status() == "ready"


@pytest.mark.req("BR-26")
@pytest.mark.parametrize(
    "days, accepted",
    [(-1, False), (0, False), (1, True)],
    ids=["dun", "bugun", "yarin"],
)
def test_sonraki_bakim_tarihi_teslim_gununden_sonra(ready, days, accepted):
    # Saat 10:00 İstanbul; teslim günü 22.10.2026.
    when = date(2026, 10, 22) + timedelta(days=days)
    if accepted:
        assert ready.close(next_service_date=when).next_service_date == when
        return
    with pytest.raises(ValidationError) as refused:
        ready.close(next_service_date=when)
    assert refused.value.field == "next_service_date"


@pytest.mark.req("BR-26")
def test_teslim_gunu_istanbul_gunudur(ready):
    """21:30 UTC İstanbul'da ertesi gündür (00:30); UTC günü yanlış sonuç verir."""
    ready.clock.advance(timedelta(hours=14, minutes=30))  # 21:30 UTC, 00:30 İstanbul
    with pytest.raises(ValidationError):
        ready.close(next_service_date=date(2026, 10, 23))
    assert ready.close(next_service_date=date(2026, 10, 24)).next_service_date


@pytest.mark.req("BR-26")
def test_sonraki_bakim_istege_baglidir(ready):
    slip = ready.close()
    assert (slip.next_service_km, slip.next_service_date) == (None, None)


# --- Tek işlem ve kayıtlar (BR-14, BR-22, NFR-07) -----------------------------


@pytest.mark.req("BR-14")
@pytest.mark.req("BR-22")
def test_kapanis_durumu_imzayi_gecmisi_ve_km_okumasini_birlikte_yazar(ready):
    slip = ready.close(next_service_km=99_200)
    signature = ready.session.get(Signature, slip.signature_id)
    assert signature.signer_role == "received_by"
    assert signature.signer_name == "Deneme Teslim Alan"
    change = ready.session.scalar(
        select(StatusChange).where(
            StatusChange.work_order_id == ready.order.id,
            StatusChange.to_status == "delivered",
        )
    )
    assert (change.from_status, change.changed_at) == ("ready", ready.clock.now())
    reading = ready.session.scalar(
        select(OdometerReading).where(OdometerReading.source == "delivery")
    )
    assert (reading.km, reading.work_order_id) == (KM_IN + 70, ready.order.id)
    assert slip.delivered_by_id == ready.advisor.id
    assert ready.session.get(WorkOrder, ready.order.id).closed_at == ready.clock.now()


@pytest.mark.req("FR-19")
def test_imza_meta_verisiz_saklanir(ready):
    slip = ready.close(signature=signature_png(text="Gizli Yazar"))
    data = ready.session.get(Signature, slip.signature_id).data
    assert b"Gizli Yazar" not in data and data.startswith(b"\x89PNG")


@pytest.mark.req("BR-14")
def test_fis_degistirilemez_ve_silinemez(ready):
    slip = ready.close()
    for statement in (
        update(ServiceSlip).where(ServiceSlip.id == slip.id).values(km_out=1),
        text("DELETE FROM service_slip"),
    ):
        with pytest.raises(DatabaseError):
            with ready.session.begin_nested():
                ready.session.execute(statement)


# --- Servis fişi: onaylı kalemler ve toplam (BR-03, NFR-08) -------------------


@pytest.mark.req("BR-03")
@pytest.mark.req("FR-14")
def test_fis_toplami_onayli_kalemlerin_toplamidir_ertelenen_girmez(ready):
    slip = ready.close()
    # İşçilik 0,33 × 1.001 = 330,33 TL; KDV 66,066 → 66,07 TL (BR-03 örneği).
    # Parça 2.400 TL; KDV 480 TL. Ertelenen 2.400 TL toplama girmez.
    assert slip.total_net_kurus == 33_033 + 240_000
    assert slip.total_vat_kurus == 6_607 + 48_000
    assert slip.total_kurus == 273_033 + 54_607
    view = delivery.delivery_view(
        ready.session, ready.clock, ready.actor, ready.order.id
    )
    assert [line.line.id for line in view.approved] == [ready.labor.id, ready.part.id]
    assert [line.line.id for line in view.deferred] == [ready.rear.id]
    assert view.slip.totals.total_kurus == slip.total_kurus
    assert view.totals == view.slip.totals


@pytest.mark.req("BR-14")
def test_teslimden_sonra_kalem_eklenmez_ve_degistirilmez(ready):
    from servisflow.services import workorders

    ready.close()
    with pytest.raises(ConflictError):
        workorders.delete_line(ready.session, ready.actor, ready.rear.id)
    assert ready.count(LineItem, LineItem.work_order_id == ready.order.id) == 3


# --- Görünüm ve araç kartı (FR-14, FR-15, FR-32) -------------------------------


@pytest.mark.req("FR-14")
def test_teslimden_once_gorunum_kontrol_bilgisi_ve_fis_onizlemesi_verir(ready):
    make_line(ready.session, ready.clock, ready.order)
    view = delivery.delivery_view(
        ready.session, ready.clock, ready.actor, ready.order.id
    )
    assert view.km_in == KM_IN
    assert view.proposed_count == 1
    assert view.slip is None
    assert view.totals.total_kurus == 273_033 + 54_607


@pytest.mark.req("FR-15")
@pytest.mark.req("FR-32")
def test_arac_kartinda_ertelenen_isler_ve_sonraki_bakim(ready):
    ready.close(next_service_km=99_200, next_service_date=date(2027, 3, 12))
    card = vehicles.vehicle_card(ready.session, ready.actor, ready.order.vehicle_id)
    assert [line.description for line in card.deferred_lines] == ["Arka balata takımı"]
    assert (card.next_service_km, card.next_service_date) == (99_200, date(2027, 3, 12))
    assert card.last_reading.km == KM_IN + 70


@pytest.mark.req("FR-19")
def test_fis_imzasi_yalniz_teslimden_sonra_okunur(ready):
    with pytest.raises(NotFoundError):
        delivery.slip_signature(ready.session, ready.actor, ready.order.id)
    ready.close()
    png = delivery.slip_signature(ready.session, ready.actor, ready.order.id)
    assert png.startswith(b"\x89PNG")


# --- Linkteki karar teslimden sonra kapanır (BR-11) ---------------------------


@pytest.mark.req("BR-11")
def test_teslimden_sonra_linkten_ve_telefondan_karar_yazilmaz(session, clock):
    shop = Shop(session, clock)
    token = shop.token()
    seen = shop.round()
    shop.submit(token, shop.decisions(rear="deferred"))
    _status(session, shop.order, "ready")
    delivery.close_work_order(
        session, clock, shop.actor, shop.order.id, handover(km_out=KM_IN)
    )
    signed = approvals.sign("Deneme Müşteri", True, signature_png())
    with pytest.raises(NotFoundError):
        approvals.submit_customer_decision(
            session, clock, KEY, token, shop.decisions(), seen, signed
        )
    with pytest.raises(ConflictError):
        approvals.record_phone_decision(
            session, clock, shop.actor, shop.order.id, shop.decisions(), seen, "Ad"
        )
    assert shop.statuses() == ["approved", "approved", "deferred"]
