"""Genel arama, hızlı araç kaydı ve araç kartı (UC-02; FR-03, FR-04, FR-15).

Veri servis fonksiyonlarıyla kurulur; beklenen değerler FR ve BR metninden
yazıldı. İş emri UC-03'ün kabul servisiyle açılır; kalemler UC-04'ün
servisleri gelene kadar `factories` ile gerçek tablolara yazılır.
"""

import io
from datetime import timedelta

import pytest
from factories import make_line, make_staff
from PIL import Image
from sqlalchemy import func, select

from servisflow.repository.codes import ApprovalStatus
from servisflow.repository.models import Customer, Vehicle
from servisflow.services.access import Actor, Role
from servisflow.services.errors import (
    DuplicateError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.intake import (
    REQUIRED_ANGLES,
    PhotoAngle,
    PhotoUpload,
    create_intake,
)
from servisflow.services.vehicles import (
    SEARCH_LIMIT,
    MatchReason,
    NewCustomer,
    register_vehicle,
    search,
    search_customers,
    vehicle_card,
)
from servisflow.services.workflow import Status, transition

ADVISOR = Actor(staff_id=1, role=Role.ADVISOR)
MANAGER = Actor(staff_id=2, role=Role.MANAGER)
TECHNICIAN = Actor(staff_id=3, role=Role.TECHNICIAN)


def _jpeg():
    out = io.BytesIO()
    Image.new("RGB", (16, 16), "gray").save(out, format="JPEG")
    return out.getvalue()


JPEG = _jpeg()


def owner(full_name="Elif Örnek", phone="0555 000 00 01"):
    return NewCustomer(
        full_name=full_name, phone=phone, kind="person", contact_consent=True
    )


def register(session, clock, plate="34 ABC 123", owner_=None, **kw):
    return register_vehicle(
        session,
        clock,
        ADVISOR,
        plate=plate,
        plate_foreign=kw.pop("plate_foreign", False),
        brand=kw.pop("brand", "Fiat"),
        model=kw.pop("model", "Egea"),
        owner=owner_ if owner_ is not None else owner(),
        **kw,
    )


def plates(result):
    return [hit.vehicle.plate_normalized for hit in result.hits]


def count_rows(session, model):
    return session.scalar(select(func.count()).select_from(model))


# --- Arama (FR-03) ------------------------------------------------------------


@pytest.mark.req("FR-03")
@pytest.mark.parametrize("text", ["34abc123", "34 ABC 123", "34 abc 123", "34abc"])
def test_farkli_yazilan_plaka_ayni_araci_bulur(session, clock, text):
    vehicle = register(session, clock, plate="34ABC123")
    result = search(session, ADVISOR, text)
    assert [hit.vehicle.id for hit in result.hits] == [vehicle.id]
    assert result.hits[0].reasons == (MatchReason.PLATE,)


@pytest.mark.req("FR-03")
def test_sasinin_son_6_hanesi_araci_bulur(session, clock):
    vehicle = register(session, clock, vin="VF1RFB00X56123456")
    register(session, clock, plate="06DEF456", vin="VF1123456RFB99999")
    result = search(session, ADVISOR, "123456")
    assert [hit.vehicle.id for hit in result.hits] == [vehicle.id]
    assert result.hits[0].reasons == (MatchReason.VIN,)


@pytest.mark.req("FR-03")
@pytest.mark.parametrize("text", ["0555 000 00 01", "5550000001", "(555) 000-00-01"])
def test_telefonla_aramada_musterinin_tum_araclari_gelir(session, clock, text):
    first = register(session, clock, plate="34ABC123")
    second = register(session, clock, plate="34ABC124", owner_=first.customer_id)
    register(session, clock, plate="06DEF456", owner_=owner("Ali Deneme", "5550000002"))
    result = search(session, ADVISOR, text)
    assert {hit.vehicle.id for hit in result.hits} == {first.id, second.id}
    assert all(hit.reasons == (MatchReason.PHONE,) for hit in result.hits)


@pytest.mark.req("FR-03")
@pytest.mark.parametrize(
    "text, found",
    [("0001", True), ("0555", True), ("0555 000", True), ("01234", False)],
)
def test_kismi_telefonda_bastaki_0_numaranin_basini_gosterir(
    session, clock, text, found
):
    elif_ = register(session, clock, plate="34ABC123")
    register(session, clock, plate="06DEF456", owner_=owner("Ali Deneme", "5329912340"))
    expected = [elif_.id] if found else []
    assert [hit.vehicle.id for hit in search(session, ADVISOR, text).hits] == expected
    customers = search_customers(session, ADVISOR, text)
    assert [c.id for c in customers] == ([elif_.customer_id] if found else [])


@pytest.mark.req("FR-03")
@pytest.mark.parametrize(
    "full_name, text",
    [
        ("Elif Örnek", "elif"),
        ("Elif Örnek", "ELİF ÖRNEK"),
        ("Işıl Şahin", "IŞIL"),
        ("Işıl Şahin", "ışıl şahin"),
        ("İsmail Çelik", "ismail"),
        ("Örnek Lojistik Ltd.", "lojistik"),
        ("Ismail Kilic", "ismail"),
        ("Ismail Kilic", "ISMAIL"),
        ("Ismail Kilic", "ismail kilic"),
        ("Elif Örnek", "ELIF"),
        ("İsmail Kılıç", "ismail kilic"),
        ("Elif Ornek", "elif örnek"),
    ],
)
def test_musteri_adi_turkce_buyuk_kucuk_harf_duyarsiz_bulunur(
    session, clock, full_name, text
):
    vehicle = register(session, clock, owner_=owner(full_name))
    result = search(session, ADVISOR, text)
    assert [hit.vehicle.id for hit in result.hits] == [vehicle.id]
    assert result.hits[0].reasons == (MatchReason.NAME,)


@pytest.mark.req("FR-03")
def test_birden_cok_olcute_uyan_arac_bir_kez_ve_her_nedenle_gelir(session, clock):
    vehicle = register(
        session, clock, vin="VF1RFB00X51234567", owner_=owner(phone="5551234567")
    )
    result = search(session, ADVISOR, "1234567")
    assert [hit.vehicle.id for hit in result.hits] == [vehicle.id]
    assert result.hits[0].reasons == (MatchReason.VIN, MatchReason.PHONE)


@pytest.mark.req("FR-03")
def test_plaka_eslesmesi_ad_eslesmesinden_once_gelir(session, clock):
    by_name = register(session, clock, plate="06DEF456", owner_=owner("Bora 34AB"))
    by_plate = register(session, clock, plate="34AB12", owner_=owner("Ayşe Deneme"))
    result = search(session, ADVISOR, "34ab")
    assert [hit.vehicle.id for hit in result.hits] == [by_plate.id, by_name.id]


@pytest.mark.req("FR-03")
def test_sasinin_sonu_kismi_plaka_eslesmesinden_once_gelir(session, clock):
    by_vin = register(session, clock, plate="06DEF456", vin="VF1RFB00X56123456")
    by_plate = register(session, clock, plate="AB123456", plate_foreign=True)
    result = search(session, ADVISOR, "123456")
    assert [hit.vehicle.id for hit in result.hits] == [by_vin.id, by_plate.id]


@pytest.mark.req("FR-03")
def test_sonuc_yoksa_plaka_bicimindeki_girdi_yeni_kayit_icin_doner(session, clock):
    register(session, clock)
    result = search(session, ADVISOR, "35 xyz 99")
    assert result.hits == [] and result.plate_candidate == "35 XYZ 99"


@pytest.mark.req("FR-03")
@pytest.mark.parametrize(
    "text, candidate, foreign",
    [
        ("35-XYZ-99", "35 XYZ 99", False),
        ("35 xyz-99", "35 XYZ 99", False),
        ("AB 123", "AB123", True),
        ("b-ab-1234", "BAB1234", True),
    ],
)
def test_sonuc_yoksa_tireli_ve_yabanci_plaka_yeni_kayit_icin_doner(
    session, clock, text, candidate, foreign
):
    register(session, clock)
    result = search(session, ADVISOR, text)
    assert result.hits == []
    assert result.plate_candidate == candidate
    assert result.plate_candidate_foreign is foreign


@pytest.mark.req("FR-03")
@pytest.mark.parametrize("text", ["Zeynep", "3", "34AA", "AB123"])
def test_plaka_bicimi_olmayan_ya_da_sonuc_veren_girdide_plaka_onerisi_yok(
    session, clock, text
):
    register(session, clock, plate="AB1234", plate_foreign=True)
    assert search(session, ADVISOR, text).plate_candidate is None


@pytest.mark.req("FR-03")
@pytest.mark.parametrize("text", ["", " ", "3", "a%", "%%", "__", "a_"])
def test_kisa_ya_da_joker_karakterli_girdi_her_seyi_dondurmez(session, clock, text):
    register(session, clock, owner_=owner("Ayşe Deneme"))
    assert search(session, ADVISOR, text).hits == []


@pytest.mark.req("FR-03")
def test_arama_en_fazla_50_arac_dondurur_once_plaka_eslesmeleri(session, clock):
    customer = register(session, clock, plate="34AA100").customer_id
    for n in range(101, 101 + SEARCH_LIMIT):
        register(session, clock, plate=f"34AA{n}", owner_=customer)
    named = register(session, clock, plate="06BB100", owner_=owner("Mert 34AA"))
    named = named.customer_id
    for n in range(101, 105):
        register(session, clock, plate=f"06BB{n}", owner_=named)
    hits = search(session, ADVISOR, "34AA").hits
    assert len(hits) == SEARCH_LIMIT
    assert all(hit.reasons == (MatchReason.PLATE,) for hit in hits)


def fleet(session, clock, plates, **owner_fields):
    """Aynı müşteriye kayıtlı araçlar; ilk aracı döndürür."""
    first = register(session, clock, plate=plates[0], owner_=owner(**owner_fields))
    for plate in plates[1:]:
        register(session, clock, plate=plate, owner_=first.customer_id)
    return first


@pytest.mark.req("FR-03")
def test_tam_plaka_eslesmesi_sinirda_kesilmez_ve_ilk_gelir(session, clock):
    fleet(session, clock, [f"{city:02d}AB123" for city in range(1, SEARCH_LIMIT + 1)])
    exact = register(session, clock, plate="AB123", plate_foreign=True)
    result = search(session, ADVISOR, "AB 123")
    assert result.hits[0].vehicle.id == exact.id
    assert len(result.hits) == SEARCH_LIMIT and result.truncated


@pytest.mark.req("FR-03")
def test_sasi_eslesmesi_cok_sayida_kismi_plaka_eslesmesinde_kesilmez(session, clock):
    fleet(session, clock, [f"34AA12{n:02d}" for n in range(SEARCH_LIMIT)])
    by_vin = register(session, clock, plate="06ZZ999", vin="VF1RFB00X5634AA12")
    result = search(session, ADVISOR, "34AA12")
    assert result.hits[0].vehicle.id == by_vin.id
    assert result.hits[0].reasons == (MatchReason.VIN,)
    assert result.truncated


@pytest.mark.req("FR-03")
def test_telefonla_50den_fazla_arac_kesildigini_bildirir(session, clock):
    fleet(session, clock, [f"34AA{n}" for n in range(100, 101 + SEARCH_LIMIT)])
    result = search(session, ADVISOR, "0555 000 00 01")
    assert len(result.hits) == SEARCH_LIMIT and result.truncated


@pytest.mark.req("FR-03")
def test_sonuc_sinirin_altindaysa_kesilme_bildirilmez(session, clock):
    fleet(session, clock, [f"34AA{n}" for n in range(100, 100 + SEARCH_LIMIT)])
    result = search(session, ADVISOR, "0555 000 00 01")
    assert len(result.hits) == SEARCH_LIMIT and not result.truncated


@pytest.mark.req("FR-03")
def test_listelenen_aracin_butun_eslesme_nedenleri_yazilir(session, clock):
    fleet(
        session,
        clock,
        [f"06BB{n}" for n in range(100, 100 + SEARCH_LIMIT)],
        full_name="34AA Lojistik",
    )
    both = register(session, clock, plate="34AA100", owner_=owner("34AA Lojistik"))
    hit = next(
        h for h in search(session, ADVISOR, "34AA").hits if h.vehicle.id == both.id
    )
    assert hit.reasons == (MatchReason.PLATE, MatchReason.NAME)


# --- Hızlı kayıt (FR-04) -------------------------------------------------------


@pytest.mark.req("FR-04")
def test_yeni_musteriyle_kayit_normalize_degerleri_saklar(session, clock):
    vehicle = register(
        session,
        clock,
        plate="34 abc 123",
        vin="vf1rfb00x56123456",
        model_year=2019,
        color=" Beyaz ",
        owner_=owner(" Elif   Örnek ", "(0555) 000-00-01"),
    )
    card = vehicle_card(session, ADVISOR, vehicle.id)
    assert card.vehicle.plate_normalized == "34ABC123"
    assert card.vehicle.vin == "VF1RFB00X56123456"
    assert (card.vehicle.model_year, card.vehicle.color) == (2019, "Beyaz")
    assert (card.owner.full_name, card.owner.phone) == ("Elif Örnek", "5550000001")
    assert card.owner.kind == "person" and card.owner.contact_consent is True


@pytest.mark.req("FR-04")
def test_kayitli_musteri_sahip_olarak_secilir(session, clock):
    first = register(session, clock)
    second = register(session, clock, plate="06DEF456", owner_=first.customer_id)
    assert second.customer_id == first.customer_id
    assert count_rows(session, Customer) == 1


@pytest.mark.req("FR-04")
def test_yabanci_plaka_isaretlenince_bicim_denetimi_atlanir(session, clock):
    vehicle = register(session, clock, plate="B AB 1234", plate_foreign=True)
    assert vehicle.plate_normalized == "BAB1234" and vehicle.plate_foreign


@pytest.mark.req("FR-04")
@pytest.mark.parametrize("plate", ["34ABC123", "34 abc 123"])
def test_ayni_plaka_ikinci_kez_var_olan_aracla_reddedilir(session, clock, plate):
    first = register(session, clock, plate="34ABC123")
    with pytest.raises(DuplicateError) as error:
        register(session, clock, plate=plate, owner_=owner("Ali Deneme"))
    assert (error.value.field, error.value.existing_id) == ("plate", first.id)
    assert count_rows(session, Vehicle) == 1 and count_rows(session, Customer) == 1


@pytest.mark.req("BR-05")
def test_ayni_sasi_ikinci_kez_var_olan_aracla_reddedilir(session, clock):
    first = register(session, clock, vin="VF1RFB00X56123456")
    with pytest.raises(DuplicateError) as error:
        register(session, clock, plate="06DEF456", vin="vf1rfb00x56123456")
    assert (error.value.field, error.value.existing_id) == ("vin", first.id)


@pytest.mark.req("FR-04")
@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"plate": "82 ABC 123"}, "plate"),
        ({"plate": "34 ABÇ 12"}, "plate"),
        ({"plate": ""}, "plate"),
        ({"brand": "  "}, "brand"),
        ({"brand": "x" * 51}, "brand"),
        ({"model": ""}, "model"),
        ({"vin": "VF1RFB00X5612345"}, "vin"),
        ({"vin": "VF1RFB00I56123456"}, "vin"),
        ({"model_year": 1899}, "model_year"),
        ({"model_year": 2028}, "model_year"),  # saat 2026: en çok gelecek yıl
        ({"color": "x" * 31}, "color"),
        ({"owner_": owner(phone="4550000001")}, "owner.phone"),
        ({"owner_": owner(full_name=" ")}, "owner.full_name"),
        ({"owner_": owner(full_name="x" * 101)}, "owner.full_name"),
        ({"brand": "Fi\x00at"}, "brand"),
        ({"model": "Eg\x1bea"}, "model"),
        ({"color": "Kırmızı\x07"}, "color"),
        ({"owner_": owner(full_name="Elif\x00 Örnek")}, "owner.full_name"),
    ],
)
def test_gecersiz_alan_alan_adiyla_reddedilir_ve_hicbir_sey_yazilmaz(
    session, clock, overrides, field
):
    with pytest.raises(ValidationError) as error:
        register(session, clock, **overrides)
    assert error.value.field == field
    assert count_rows(session, Vehicle) == 0 and count_rows(session, Customer) == 0


@pytest.mark.req("FR-04")
@pytest.mark.xfail(strict=True, reason="boşluk teke indirilip sonra denetleniyor")
@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"brand": "Fi\tat"}, "brand"),
        ({"model": "\x1fEgea"}, "model"),
        ({"color": "Kırmızı\n"}, "color"),
        ({"owner_": owner(full_name="Elif\x85Örnek")}, "owner.full_name"),
    ],
)
def test_metin_alani_bosluk_turu_denetim_karakteri_tasimaz(
    session, clock, overrides, field
):
    with pytest.raises(ValidationError) as error:
        register(session, clock, **overrides)
    assert error.value.field == field
    assert count_rows(session, Vehicle) == 0 and count_rows(session, Customer) == 0


@pytest.mark.req("FR-04")
@pytest.mark.parametrize("year", [1900, 2027, None])
def test_model_yili_sinirlari(session, clock, year):
    assert register(session, clock, model_year=year).model_year == year


@pytest.mark.req("FR-04")
def test_olmayan_musteri_sahip_secilemez(session, clock):
    with pytest.raises(NotFoundError):
        register(session, clock, owner_=999)


# --- Araç kartı (FR-15) -------------------------------------------------------


def open_work_order(session, clock, vehicle, km):
    """Araca bağlı kabul ve Açık iş emri (UC-03 servisi)."""
    advisor = Actor(make_staff(session, Role.ADVISOR).id, Role.ADVISOR)
    return create_intake(
        session,
        clock,
        advisor,
        vehicle.id,
        km_in=km,
        complaint=f"Şikâyet {km}",
        photos=[PhotoUpload(PhotoAngle(a), JPEG) for a in REQUIRED_ANGLES],
        handed_over_by="Deneme Müşteri",
        declaration_accepted=True,
    )


def close(session, clock, work_order):
    advisor = Actor(work_order.advisor_id, Role.ADVISOR)
    transition(session, clock, advisor, work_order.id, Status.CANCELLED, "Deneme")


@pytest.mark.req("FR-15")
def test_yeni_aracin_kartinda_is_emri_ve_ertelenen_kalem_yok(session, clock):
    card = vehicle_card(session, ADVISOR, register(session, clock).id)
    assert card.work_orders == [] and card.deferred_lines == []


@pytest.mark.req("FR-15")
def test_kart_is_emirlerini_yeniden_eskiye_ertelenen_kalemleri_ayri_gosterir(
    session, clock
):
    vehicle = register(session, clock)
    older = open_work_order(session, clock, vehicle, km=72_300)
    deferred = make_line(session, clock, older, ApprovalStatus.DEFERRED)
    make_line(session, clock, older, ApprovalStatus.APPROVED)
    close(session, clock, older)
    clock.advance(timedelta(days=30))
    newer = open_work_order(session, clock, vehicle, km=84_200)
    make_line(session, clock, newer, ApprovalStatus.PROPOSED)
    other = register(session, clock, plate="06DEF456", owner_=vehicle.customer_id)
    make_line(
        session,
        clock,
        open_work_order(session, clock, other, km=10_000),
        ApprovalStatus.DEFERRED,
    )

    card = vehicle_card(session, MANAGER, vehicle.id)

    assert [row.number for row in card.work_orders] == [newer.number, older.number]
    assert [row.km_in for row in card.work_orders] == [84_200, 72_300]
    assert card.work_orders[0].status == "open"
    assert [(line.id, line.work_order_number) for line in card.deferred_lines] == [
        (deferred.id, older.number)
    ]


@pytest.mark.req("FR-15")
def test_olmayan_arac_karti_bulunamaz(session):
    with pytest.raises(NotFoundError):
        vehicle_card(session, ADVISOR, 999)


# --- Yetki (NFR-04) -----------------------------------------------------------


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(
    "call",
    [
        lambda s, c: search(s, TECHNICIAN, "34ABC123"),
        lambda s, c: search_customers(s, TECHNICIAN, "Elif"),
        lambda s, c: vehicle_card(s, TECHNICIAN, 1),
        lambda s, c: register_vehicle(
            s, c, TECHNICIAN, "34ABC123", False, "Fiat", "Egea", owner()
        ),
    ],
)
def test_teknisyen_arama_kayit_ve_kart_yapamaz(session, clock, call):
    with pytest.raises(PermissionDeniedError):
        call(session, clock)


# --- Sahip seçimi (FR-04) -----------------------------------------------------


@pytest.mark.req("FR-04")
@pytest.mark.parametrize("text", ["ışıl", "0555 000 00 07", "5550000007"])
def test_musteri_ad_ya_da_telefonla_sahip_olarak_bulunur(session, clock, text):
    vehicle = register(session, clock, owner_=owner("Işıl Şahin", "5550000007"))
    register(session, clock, plate="06DEF456", owner_=owner("Ali Deneme"))
    found = search_customers(session, ADVISOR, text)
    assert [customer.id for customer in found] == [vehicle.customer_id]


@pytest.mark.req("FR-04")
@pytest.mark.parametrize("text", ["", "a", "%%"])
def test_kisa_ya_da_anlamsiz_girdi_musteri_dondurmez(session, clock, text):
    register(session, clock)
    assert search_customers(session, ADVISOR, text) == []
