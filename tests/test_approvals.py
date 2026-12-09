"""Ek iş onayı servisi (UC-06; FR-11, FR-12, FR-13; BR-10, BR-11, BR-22; KT-1).

Biçimsel modelin (doğrulama çerçevesi, Bölüm 3.7) saf yöntemde bulduğu iki
hata yolu burada sırayla yeniden üretilir: D4 (`test_linkten_onaydan_sonra_
telefon_karari_kaydedilmez`) ve D3 (`test_telefon_kararindan_sonra_link_
karari_degistirmez`). Eş zamanlı biçimleri `test_api_concurrency.py`'dedir.
Kişiler, plakalar ve numaralar sentetiktir.
"""

import hashlib
import io
from datetime import timedelta

import pytest
from factories import make_line, make_staff, make_work_order
from PIL import Image, ImageDraw, PngImagePlugin
from sqlalchemy import func, select, update

from servisflow.repository.models import (
    Approval,
    ApprovalLink,
    Finding,
    LineItem,
    Photo,
    ShopSettings,
    Signature,
    WorkOrder,
)
from servisflow.services import approvals
from servisflow.services.access import Actor, Role
from servisflow.services.approvals import DecisionOutcome
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.workflow import offer_round

KEY = b"k" * 32
BASE = "https://servis.example/"
APPROVED, DEFERRED = "approved", "deferred"


def signature_png(width=600, height=200, blank=False, text=None) -> bytes:
    """Saydam zeminde çizilmiş bir imza; `text` PNG'ye meta veri parçası ekler."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    if not blank:
        ImageDraw.Draw(image).line(
            [(20, height // 2), (width // 2, 20), (width - 20, height - 20)],
            fill=(15, 23, 42, 255),
            width=4,
        )
    info = PngImagePlugin.PngInfo()
    if text:
        info.add_text("Author", text)
    out = io.BytesIO()
    image.save(out, format="PNG", pnginfo=info)
    return out.getvalue()


def _status(session, work_order, status):
    closed = status in ("delivered", "cancelled")
    session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == work_order.id)
        .values(
            status=status,
            closed_at=work_order.opened_at if closed else None,
            cancel_reason="Müşteri vazgeçti." if status == "cancelled" else None,
        )
    )
    session.refresh(work_order)


class Shop:
    """Teşhis'te bir iş emri: kırmızı bulgu ve fotoğrafı, bulguya bağlı iki
    fiyatlı öneri (ön balata 2.400 + 1.500 TL → KDV dahil 4.680 TL) ve
    bulgusuz bir öneri (arka balata 1.700 TL → 2.040 TL)."""

    def __init__(self, session, clock, accepted=False):
        self.session, self.clock = session, clock
        session.add(
            ShopSettings(
                name="Deneme Oto Servis",
                phone="2165550101",
                address="Deneme Mah. Örnek Sok. No: 1",
                hourly_rate_kurus=150_000,
                default_vat_rate=20,
            )
        )
        self.advisor = make_staff(session, Role.ADVISOR)
        self.tech = make_staff(session, Role.TECHNICIAN)
        self.actor = Actor(self.advisor.id, Role.ADVISOR)
        self.order = make_work_order(session, clock, self.advisor, self.tech)
        if accepted:
            make_line(session, clock, self.order, APPROVED).approval_channel = (
                "in_person"
            )
        _status(session, self.order, "diagnosis")
        self.finding = Finding(
            work_order_id=self.order.id,
            technician_id=self.tech.id,
            color="urgent",
            note="Ön balatalar 2 mm.",
            created_at=clock.now(),
        )
        session.add(self.finding)
        session.flush()
        self.photo = Photo(
            finding_id=self.finding.id,
            angle="finding",
            data=b"bulgu",
            size_bytes=5,
            created_at=clock.now(),
        )
        self.intake_photo = Photo(
            intake_id=self.order.intake_id,
            angle="front",
            data=b"on",
            size_bytes=2,
            created_at=clock.now(),
        )
        session.add_all([self.photo, self.intake_photo])
        self.front = make_line(session, clock, self.order)
        self.front.finding_id = self.finding.id
        self.labor = make_line(session, clock, self.order)
        self.labor.finding_id = self.finding.id
        self.labor.unit_price_kurus = 150_000
        self.rear = make_line(session, clock, self.order)
        self.rear.unit_price_kurus = 170_000
        session.flush()

    def request(self, key=KEY):
        return approvals.request_approval(
            self.session, self.clock, self.actor, self.order.id, key, BASE
        )

    def token(self, key=KEY):
        return self.request(key).url.rsplit("/", 1)[1]

    def decisions(self, front=APPROVED, rear=DEFERRED):
        return {self.front.id: front, self.labor.id: front, self.rear.id: rear}

    def round(self):
        return offer_round(self.session, self.order.id)

    def submit(self, token, decisions=None, png=None, **kw):
        signed = approvals.sign(
            kw.get("name", "Deneme Müşteri"),
            kw.get("declaration", True),
            png or signature_png(),
        )
        return approvals.submit_customer_decision(
            self.session,
            self.clock,
            KEY,
            token,
            decisions or self.decisions(),
            kw.get("seen_round", self.round()),
            signed,
        )

    def phone(self, decisions=None, name="Deneme Müşteri"):
        return approvals.record_phone_decision(
            self.session,
            self.clock,
            self.actor,
            self.order.id,
            decisions or self.decisions(),
            self.round(),
            name,
        )

    def statuses(self):
        self.session.expire_all()
        return [line.approval_status for line in (self.front, self.labor, self.rear)]

    def count(self, model):
        return self.session.scalar(select(func.count()).select_from(model))


@pytest.fixture
def shop(session, clock):
    return Shop(session, clock)


# --- Onay isteme (FR-11, BR-11) -----------------------------------------------


@pytest.mark.req("FR-11")
def test_onay_istegi_link_ve_mesaj_uretir_onay_bekliyora_gecer(shop):
    prepared = shop.request()
    token = prepared.url.rsplit("/", 1)[1]
    assert prepared.url == f"https://servis.example/l/{token}"
    assert len(token) >= 43  # 256 bit, en az 128 bit (BR-11)
    assert "Deneme Oto Servis" in prepared.message
    assert "34 TST" in prepared.message and prepared.url in prepared.message
    assert prepared.whatsapp_url.startswith("https://wa.me/90555")
    assert "%20" in prepared.whatsapp_url and "Deneme" in prepared.whatsapp_url
    shop.session.refresh(shop.order)
    assert shop.order.status == "awaiting_approval"


@pytest.mark.req("BR-11")
def test_ikinci_onay_isteginde_ayni_link_kullanilir(shop):
    """UC-06 2b ve biçimsel modelde D5: iş emrinin en çok bir linki vardır."""
    first = shop.request()
    assert shop.request().url == first.url  # Onay bekliyor'da yeniden istek
    shop.submit(first.url.rsplit("/", 1)[1])
    proposal = make_line(shop.session, shop.clock, shop.order)
    assert shop.request().url == first.url  # İşlemde'de yeni ek iş
    assert shop.count(ApprovalLink) == 1
    assert proposal.approval_status == "proposed"


@pytest.mark.req("NFR-05")
def test_link_anahtari_veritabaninda_saklanmaz(shop):
    token = shop.token()
    link = shop.session.scalar(select(ApprovalLink))
    assert token not in (link.token_hash, link.token_seed)
    assert link.token_hash == hashlib.sha256(token.encode()).hexdigest()


@pytest.mark.req("BR-11")
def test_sunucu_anahtari_degisince_link_yenilenir_eskisi_gecersizlesir(shop):
    old = shop.token()
    new = shop.token(key=b"z" * 32)
    assert new != old
    assert shop.count(ApprovalLink) == 1
    with pytest.raises(NotFoundError):
        approvals.customer_view(shop.session, shop.clock, KEY, old)
    assert approvals.customer_view(
        shop.session, shop.clock, b"z" * 32, new
    ).decision_open


@pytest.mark.req("BR-10")
def test_fiyati_eksik_kalemle_onay_istenmez(shop):
    """UC-06 2a: hiçbir şey değişmez, link üretilmez."""
    shop.rear.unit_price_kurus = None
    shop.session.flush()
    with pytest.raises(ConflictError, match="Fiyatı girilmemiş 1"):
        shop.request()
    shop.session.refresh(shop.order)
    assert shop.order.status == "diagnosis"
    assert shop.count(ApprovalLink) == 0


@pytest.mark.req("BR-10")
def test_onay_bekliyorda_onerisi_kalmayan_is_emrinde_onay_istenmez(shop):
    """2a, 7a'dan sonra da geçerli: hepsi ertelendi, iş emri Onay bekliyor'da
    ve önerilen kalem yok. "Onay iste" boş bir istek ve mesaj üretmez."""
    shop.submit(shop.token(), shop.decisions(DEFERRED, DEFERRED))
    with pytest.raises(ConflictError, match="önerilen kalem yok"):
        shop.request()


@pytest.mark.req("FR-11")
@pytest.mark.parametrize("status", ["open", "ready", "delivered", "cancelled"])
def test_onay_yalniz_teshis_ve_islemde_istenir(shop, status):
    _status(shop.session, shop.order, status)
    with pytest.raises(ConflictError):
        shop.request()


def test_teknisyen_onay_isteyemez(shop):
    tech = Actor(shop.tech.id, Role.TECHNICIAN)
    with pytest.raises(Exception, match="yetkiniz yok"):
        approvals.request_approval(
            shop.session, shop.clock, tech, shop.order.id, KEY, BASE
        )


# --- Müşteri kararı (FR-12, KT-1) -------------------------------------------------


@pytest.mark.req("FR-12")
def test_fr12_ornegi_on_onaylandi_arka_ertelendi(shop):
    token = shop.token()
    assert shop.submit(token) == DecisionOutcome.RECORDED
    assert shop.statuses() == [APPROVED, APPROVED, DEFERRED]
    approval = shop.session.scalar(select(Approval))
    assert approval.approved_total_kurus == 468_000  # 4.680,00 TL
    assert (approval.channel, approval.approver_name) == ("link", "Deneme Müşteri")
    assert approval.decided_at == shop.clock.now() and approval.declaration_accepted
    signature = shop.session.get(Signature, approval.signature_id)
    assert signature.signer_role == "vehicle_owner"
    assert signature.sha256 == hashlib.sha256(signature.data).hexdigest()
    lines = shop.session.scalars(
        select(LineItem).where(LineItem.approval_id.is_not(None))
    )
    assert {line.approval_channel for line in lines} == {"link"}
    shop.session.refresh(shop.order)
    assert shop.order.status == "in_progress"


KT1 = [
    # (daha önce onaylı kalem var mı, bu gönderimde onay var mı, sonuç)
    (True, True, "in_progress"),
    (True, False, "in_progress"),
    (False, True, "in_progress"),
    (False, False, "awaiting_approval"),
]


@pytest.mark.req("BR-12")
@pytest.mark.parametrize("earlier, now, expected", KT1)
def test_kt1_karardan_sonra_is_emri_durumu(session, clock, earlier, now, expected):
    shop = Shop(session, clock, accepted=earlier)
    decision = APPROVED if now else DEFERRED
    shop.submit(shop.token(), shop.decisions(decision, DEFERRED))
    session.refresh(shop.order)
    assert shop.order.status == expected
    # Kabuldeki kalem 2.400 TL + %20 KDV; kayıttaki tutar iş emrinin
    # karardan sonraki onaylı toplamıdır (anlık kopya, BR-10).
    approval = session.scalar(select(Approval))
    assert approval.approved_total_kurus == (
        (288_000 if earlier else 0) + (468_000 if now else 0)
    )


@pytest.mark.req("BR-10")
def test_ikinci_gonderim_hicbir_seyi_degistirmez(shop):
    """UC-06 6a: çift tıklama, geri tuşu, iki sekme."""
    token = shop.token()
    shop.submit(token)
    again = shop.submit(token, png=signature_png(width=300))
    assert again == DecisionOutcome.ALREADY_RECORDED
    assert (shop.count(Approval), shop.count(Signature)) == (1, 1)


@pytest.mark.req("BR-10")
def test_karar_verilmemis_kalemle_gonderilemez(shop):
    """UC-06 5a: gösterilen her kalem için karar gerekir; hiçbir şey yazılmaz."""
    token = shop.token()
    partial = {shop.front.id: APPROVED, shop.labor.id: APPROVED}
    with pytest.raises(ValidationError, match="Her kalem"):
        shop.submit(token, partial)
    assert shop.statuses() == ["proposed"] * 3
    assert shop.count(Approval) == 0


@pytest.mark.req("BR-10")
def test_baska_is_emrinin_kalemi_ya_da_gecersiz_karar_reddedilir(shop):
    token = shop.token()
    other = make_line(
        shop.session, shop.clock, make_work_order(shop.session, shop.clock)
    )
    with pytest.raises(ValidationError):
        shop.submit(token, {**shop.decisions(), other.id: APPROVED})
    with pytest.raises(ValidationError):
        shop.submit(token, {**shop.decisions(), shop.rear.id: "proposed"})
    assert shop.count(Approval) == 0


@pytest.mark.req("BR-10")
def test_eski_sayfadan_karar_karisik_kalemlerle_reddedilir(shop):
    """2b: ilk turun kararlı kalemi ve yeni turun önerisi aynı gönderimde."""
    token = shop.token()
    shop.submit(token)
    new = make_line(shop.session, shop.clock, shop.order)
    shop.request()
    with pytest.raises(ConflictError):
        shop.submit(token, {shop.front.id: APPROVED, new.id: APPROVED})


@pytest.mark.req("BR-10")
def test_ikinci_turda_ilk_turun_karari_tekrar_sayilmaz(shop):
    """2b: ilk turun sayfasından gelen eski gönderim, yeni tur açıkken
    "Kararınız alındı" almaz; sayfa yenilenip yeni öneriye karar verilir."""
    token = shop.token()
    shop.submit(token, shop.decisions(APPROVED, APPROVED))
    make_line(shop.session, shop.clock, shop.order)
    shop.request()
    for send in (lambda d: shop.submit(token, d), shop.phone):
        with pytest.raises(ConflictError, match="yenileyip"):
            send(shop.decisions(APPROVED, APPROVED))
    assert shop.count(Approval) == 1


@pytest.mark.req("BR-10")
def test_kaydedilmis_kararin_bir_kismi_tekrar_sayilmaz(shop):
    """6a yalnız aynı gönderimin tekrarıdır: kayıtlı kararın kalemlerinin bir
    kısmı ya da iki ayrı kararın kalemleri tekrar değildir."""
    token = shop.token()
    shop.submit(token, shop.decisions(APPROVED, APPROVED))
    with pytest.raises(ConflictError, match="yenileyip"):
        shop.submit(token, {shop.front.id: APPROVED})


@pytest.mark.req("BR-09")
@pytest.mark.parametrize("decision", [APPROVED, DEFERRED])
def test_kabulde_onaylanan_kalem_icin_karar_gonderilemez(session, clock, decision):
    """Kabulde yüz yüze onaylanan iş linkten ya da telefondan karar almaz."""
    shop = Shop(session, clock, accepted=True)
    token = shop.token()
    intake = session.scalar(
        select(LineItem).where(LineItem.approval_channel == "in_person")
    )
    for send in (lambda d: shop.submit(token, d), shop.phone):
        with pytest.raises(ValidationError, match="eşleşmiyor"):
            send({intake.id: decision})
    assert shop.count(Approval) == 0


@pytest.mark.req("BR-11")
@pytest.mark.parametrize("status", ["delivered", "cancelled"])
def test_kapanmis_is_emrine_telefon_karari_yazilmaz(shop, status):
    """Teslimden ve iptalden sonra onay eylemleri kapanır (BR-11, BR-14)."""
    shop.submit(shop.token(), shop.decisions(APPROVED, APPROVED))
    _status(shop.session, shop.order, status)
    with pytest.raises(ConflictError, match="onay beklemiyor"):
        shop.phone(shop.decisions(APPROVED, APPROVED))


@pytest.mark.req("BR-22")
@pytest.mark.parametrize(
    "kw, message",
    [
        ({"name": " "}, "Adınızı"),
        ({"name": "x" * 101}, "Adınızı"),
        ({"declaration": False}, "beyanı"),
        ({"png": signature_png(blank=True)}, "İmza alanı boş"),
        ({"png": signature_png(width=1201)}, "İmza okunamadı"),
        ({"png": signature_png(height=401)}, "İmza okunamadı"),
        ({"png": b"GIF89a" + b"0" * 40}, "İmza okunamadı"),
        ({"png": b"\x89PNG" + b"0" * (200 * 1024)}, "İmza okunamadı"),
    ],
    ids=["ad-bos", "ad-uzun", "beyan", "imza-bos", "genis", "yuksek", "gif", "buyuk"],
)
def test_ad_beyan_ve_imza_zorunludur(shop, kw, message):
    """UC-06 6, 6b; FR-19: imzasız, boş ya da sınırı aşan imzayla gönderilemez."""
    token = shop.token()
    with pytest.raises(ValidationError, match=message):
        shop.submit(token, **kw)
    assert (shop.count(Approval), shop.count(Signature)) == (0, 0)


def _png(image) -> bytes:
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def invisible_png() -> bytes:
    """Pikselleri farklı ama hepsi tam saydam: ekranda hiçbir şey yok."""
    image = Image.new("RGBA", (2, 1), (0, 0, 0, 0))
    image.putpixel((1, 0), (1, 0, 0, 0))
    return _png(image)


def faint_png() -> bytes:
    """Tek pikselde %0,4 opaklık: gözle görülmez."""
    image = Image.new("RGBA", (600, 200), (0, 0, 0, 0))
    image.putpixel((300, 100), (0, 0, 0, 1))
    return _png(image)


def tap_png() -> bytes:
    """İmza alanına tek dokunuş: 4 piksellik kalemin bıraktığı nokta."""
    image = Image.new("RGBA", (840, 400), (0, 0, 0, 0))
    ImageDraw.Draw(image).ellipse((418, 198, 422, 202), fill=(15, 23, 42, 255))
    return _png(image)


@pytest.mark.req("FR-19")
@pytest.mark.parametrize(
    "png", [invisible_png(), faint_png(), tap_png()], ids=["saydam", "soluk", "nokta"]
)
def test_gorunur_cizgisi_olmayan_imza_bos_sayilir(shop, png):
    """UC-06 6b: imza, gözle görülen bir çizgi olmalıdır. Saydam, soluk ya da
    tek dokunuşluk PNG imza olarak saklanmaz."""
    with pytest.raises(ValidationError, match="İmza alanı boş"):
        shop.submit(shop.token(), png=png)
    assert (shop.count(Approval), shop.count(Signature)) == (0, 0)


@pytest.mark.req("NFR-12")
def test_imza_meta_verisiz_saklanir(shop):
    """ADR-021: PNG'deki metin parçası (ör. yazar adı) saklanan imzada yoktur."""
    shop.submit(shop.token(), png=signature_png(text="Gizli Bilgi"))
    stored = shop.session.scalar(select(Signature)).data
    assert b"Gizli" not in stored and b"tEXt" not in stored
    with Image.open(io.BytesIO(stored)) as image:
        assert image.format == "PNG" and not image.text


# --- Biçimsel modelin hata yolları (D3, D4) -------------------------------------


@pytest.mark.req("NFR-07")
@pytest.mark.parametrize("phone", [APPROVED, DEFERRED])
def test_linkten_onaydan_sonra_telefon_karari_kaydedilmez(shop, phone):
    """D4: araç sahibi linkte Onayla der; sonra danışman telefondaki kararı
    girer. Yalnız 1 karar kaydedilir; aynı karar tekrar sayılır, farklısı
    reddedilir."""
    token = shop.token()
    shop.submit(token, shop.decisions(APPROVED, APPROVED))
    if phone == APPROVED:
        outcome = shop.phone(shop.decisions(APPROVED, APPROVED))
        assert outcome == DecisionOutcome.ALREADY_RECORDED
    else:
        with pytest.raises(ConflictError):
            shop.phone(shop.decisions(phone, phone))
    assert shop.count(Approval) == 1
    assert shop.session.scalar(select(Approval.channel)) == "link"
    assert shop.statuses() == [APPROVED] * 3


@pytest.mark.req("BR-10")
def test_telefon_kararindan_sonra_link_karari_degistirmez(shop):
    """D3: danışman telefondaki Onayla kararını girer; sonra araç sahibi
    linkte "Şimdilik değil" der. Kalem onaylandı kalır."""
    token = shop.token()
    shop.phone(shop.decisions(APPROVED, APPROVED))
    with pytest.raises(ConflictError, match="daha önce"):
        shop.submit(token, shop.decisions(DEFERRED, DEFERRED))
    assert shop.statuses() == [APPROVED] * 3
    assert (shop.count(Approval), shop.count(Signature)) == (1, 0)


@pytest.mark.req("FR-13")
def test_telefon_karari_kanal_ve_kaydedeni_saklar_imza_almaz(shop):
    """UC-06 3a: FR-12 ile aynı kurallar; kanal telefon, imza yok."""
    shop.request()
    assert shop.phone(name="Deneme Müşteri") == DecisionOutcome.RECORDED
    approval = shop.session.scalar(select(Approval))
    assert (approval.channel, approval.recorded_by_id) == ("phone", shop.advisor.id)
    assert approval.signature_id is None and not approval.declaration_accepted
    assert approval.approved_total_kurus == 468_000
    shop.session.expire_all()
    assert shop.front.approval_channel == "phone"
    (record,) = approvals.approval_records(shop.session, shop.actor, shop.order.id)
    assert (record.channel, record.signed) == ("phone", False)
    assert record.recorded_by_name == shop.advisor.full_name


@pytest.mark.req("FR-13")
def test_telefon_karari_da_her_kalemi_ister(shop):
    shop.request()
    with pytest.raises(ValidationError):
        shop.phone({shop.front.id: APPROVED})
    with pytest.raises(ValidationError):
        shop.phone(name="")


@pytest.mark.req("BR-12")
def test_onay_beklemeyen_is_emrine_karar_yazilmaz(shop):
    """Onay istenmeden önce kalemler önerildi olsa da karar yazılmaz."""
    with pytest.raises(ConflictError):
        shop.phone()
    assert shop.statuses() == ["proposed"] * 3


# --- Geçersiz ve kapanmış link (UC-06 4a, BR-11, NFR-05) ----------------------


def _attempts(shop, token):
    return [
        lambda: approvals.customer_view(shop.session, shop.clock, KEY, token),
        lambda: shop.submit(token),
        lambda: approvals.photo_bytes_for_link(shop.session, KEY, token, shop.photo.id),
    ]


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("case", ["bilinmeyen", "iptal", "teslim-31-gun"])
def test_gecersiz_iptal_ve_suresi_gecmis_link_ayni_yaniti_alir(shop, case):
    """İptalde link hemen, teslimden 30 gün sonra geçersizleşir (BR-11).
    Her durumda yalnız genel mesaj döner."""
    token = shop.token()
    if case == "bilinmeyen":
        token = "b" * 43
    else:
        status = {"iptal": "cancelled", "teslim-31-gun": "delivered"}[case]
        closed = shop.clock.now() - timedelta(days=31 if status == "delivered" else 0)
        shop.session.execute(
            update(WorkOrder)
            .where(WorkOrder.id == shop.order.id)
            .values(status=status, closed_at=closed, cancel_reason="x")
        )
    for attempt in _attempts(shop, token):
        with pytest.raises(NotFoundError) as info:
            attempt()
        assert str(info.value) == approvals.LINK_INVALID


@pytest.mark.req("FR-30")
@pytest.mark.req("BR-11")
@pytest.mark.parametrize(("days", "readable"), [(29, True), (30, True), (31, False)])
def test_teslimden_sonra_30_gun_ozet_acik_karar_kapali(shop, days, readable):
    token = shop.token()
    shop.session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == shop.order.id)
        .values(status="delivered", closed_at=shop.clock.now() - timedelta(days=days))
    )
    if not readable:
        with pytest.raises(NotFoundError):
            approvals.customer_view(shop.session, shop.clock, KEY, token)
        return
    view = approvals.customer_view(shop.session, shop.clock, KEY, token)
    assert (view.status, view.decision_open) == ("delivered", False)
    assert view.delivered_at is not None
    with pytest.raises(NotFoundError):
        shop.submit(token)
    assert shop.count(Approval) == 0


@pytest.mark.req("NFR-12")
def test_link_yalniz_kendi_is_emrinin_bulgu_fotografini_acar(shop):
    token = shop.token()
    assert (
        approvals.photo_bytes_for_link(shop.session, KEY, token, shop.photo.id)
        == b"bulgu"
    )
    other_order = make_work_order(shop.session, shop.clock)
    other_finding = Finding(
        work_order_id=other_order.id,
        technician_id=shop.tech.id,
        color="ok",
        created_at=shop.clock.now(),
    )
    shop.session.add(other_finding)
    shop.session.flush()
    other_photo = Photo(
        finding_id=other_finding.id,
        angle="finding",
        data=b"x",
        size_bytes=1,
        created_at=shop.clock.now(),
    )
    shop.session.add(other_photo)
    shop.session.flush()
    for photo_id in (shop.intake_photo.id, other_photo.id, 10_000):
        with pytest.raises(NotFoundError) as info:
            approvals.photo_bytes_for_link(shop.session, KEY, token, photo_id)
        assert str(info.value) == approvals.LINK_INVALID


# --- Müşteri sayfası (S9) -----------------------------------------------------


@pytest.mark.req("FR-12")
def test_musteri_sayfasi_bulgulari_kalemleri_ve_toplami_gosterir(session, clock):
    shop = Shop(session, clock, accepted=True)
    view = approvals.customer_view(session, clock, KEY, shop.token())
    assert (view.shop_name, view.shop_phone) == ("Deneme Oto Servis", "2165550101")
    assert view.owner_first_name == "Deneme" and view.plate.startswith("34 TST")
    assert view.complaint == "Frenlerden ses geliyor."
    assert [line.total_kurus for line in view.accepted] == [288_000]
    (finding,) = view.findings
    assert (finding.color, finding.photo_ids) == ("urgent", [shop.photo.id])
    assert [line.id for line in finding.lines] == [shop.front.id, shop.labor.id]
    assert [line.id for line in view.other_lines] == [shop.rear.id]
    assert view.decision_open and view.approved_total_kurus == 288_000


@pytest.mark.req("NFR-05")
def test_musteri_sayfasinda_telefon_ve_birim_fiyat_yoktur(shop):
    view = approvals.customer_view(shop.session, shop.clock, KEY, shop.token())
    text = repr(view)
    assert "5550" not in text.replace("2165550101", "")
    assert "unit_price" not in text and "advisor" not in text


@pytest.mark.req("FR-12")
def test_onay_istenmeden_once_oneri_musteriye_gorunmez(shop):
    """2b: yeni öneri fiyatlanırken müşteri eski linki açarsa görmez."""
    token = shop.token()
    shop.submit(token)
    make_line(shop.session, shop.clock, shop.order)
    view = approvals.customer_view(shop.session, shop.clock, KEY, token)
    shown = [line.id for f in view.findings for line in f.lines] + [
        line.id for line in view.other_lines
    ]
    assert shown == [shop.front.id, shop.labor.id, shop.rear.id]
    assert not view.decision_open


@pytest.mark.req("BR-11")
def test_ilk_ve_son_acilma_zamani_kaydedilir(shop):
    token = shop.token()
    first = shop.clock.now()
    approvals.customer_view(shop.session, shop.clock, KEY, token)
    shop.clock.advance(timedelta(minutes=5))
    approvals.customer_view(shop.session, shop.clock, KEY, token)
    link = shop.session.scalar(select(ApprovalLink))
    shop.session.refresh(link)
    assert (link.first_opened_at, link.last_opened_at) == (first, shop.clock.now())


@pytest.mark.req("BR-11")
@pytest.mark.parametrize("status", ["cancelled", "delivered"])
def test_kapanmis_is_emrinin_linki_acilinca_hicbir_sey_yazilmaz(shop, status):
    """4a: iptal edilmiş ya da teslimden 30 günden çok geçmiş iş emrinin linki
    açılma zamanı da yazmaz; aynı işlemde devam eden çağıran da değişiklik
    görmez (BR-11)."""
    token = shop.token()
    _status(shop.session, shop.order, status)
    shop.order.closed_at = shop.clock.now() - timedelta(days=31)
    shop.session.flush()
    with pytest.raises(NotFoundError):
        approvals.customer_view(shop.session, shop.clock, KEY, token)
    link = shop.session.scalar(select(ApprovalLink))
    shop.session.refresh(link)
    assert (link.first_opened_at, link.last_opened_at) == (None, None)
