"""Dijital araç kabulü (UC-03; FR-05, BR-08, BR-15, NFR-12).

Veri servis fonksiyonlarıyla kurulur; beklenen değerler UC-03'ün test
fikirlerinden ve BR-08 metninden yazıldı. Fotoğraflar sentetiktir.
"""

import io
from datetime import datetime, timedelta

import pytest
from factories import make_staff, make_vehicle
from PIL import ExifTags, Image
from sqlalchemy import event, func, select

from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.repository.models import (
    Intake,
    OdometerReading,
    Photo,
    ShopSettings,
    StatusChange,
    WorkOrder,
)
from servisflow.services.access import Actor, Role
from servisflow.services.clock import ISTANBUL
from servisflow.services.errors import (
    DuplicateError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.intake import (
    PhotoAngle,
    PhotoUpload,
    create_intake,
    intake_record,
)
from servisflow.services.vehicles import vehicle_card
from servisflow.services.workflow import Status, transition

MAX_KM = 2_000_000  # BR-08
REQUIRED = ("front", "rear", "left", "right")


def jpeg(color="gray", gps=False):
    exif = Image.Exif()
    if gps:
        info = exif.get_ifd(ExifTags.IFD.GPSInfo)
        info[ExifTags.GPS.GPSLatitudeRef] = "N"
        info[ExifTags.GPS.GPSLatitude] = (41.0, 0.0, 0.0)
    out = io.BytesIO()
    Image.new("RGB", (32, 24), color).save(out, format="JPEG", exif=exif)
    return out.getvalue()


def photos(*angles):
    return [PhotoUpload(PhotoAngle(angle), jpeg()) for angle in angles]


@pytest.fixture
def advisor(session):
    return Actor(make_staff(session, Role.ADVISOR).id, Role.ADVISOR)


@pytest.fixture
def vehicle(session, clock):
    return make_vehicle(session, clock)


def intake(session, clock, actor, vehicle_id, **kw):
    args = {
        "km_in": 84_260,
        "complaint": "Frenlerden ses geliyor.",
        "photos": photos(*REQUIRED),
        "handed_over_by": "Elif Örnek",
        "declaration_accepted": True,
        **kw,
    }
    return create_intake(session, clock, actor, vehicle_id, **args)


# --- Ana akış ----------------------------------------------------------------


@pytest.mark.req("FR-05")
def test_kabul_kilitli_belgeyi_ve_acik_is_emrini_birlikte_yazar(
    session, clock, advisor, vehicle
):
    work_order = intake(
        session,
        clock,
        advisor,
        vehicle.id,
        photos=photos(*REQUIRED, "damage", "damage"),
    )

    assert work_order.status == Status.OPEN
    assert work_order.number == "2026-0001"
    assert work_order.advisor_id == advisor.staff_id
    saved = session.get(Intake, work_order.intake_id)
    assert (saved.vehicle_id, saved.km_in, saved.km_reason) == (
        vehicle.id,
        84_260,
        None,
    )
    assert saved.plate_snapshot == vehicle.plate_normalized
    assert saved.received_by_id == advisor.staff_id
    angles = session.scalars(select(Photo.angle).where(Photo.intake_id == saved.id))
    assert sorted(angles) == sorted([*REQUIRED, "damage", "damage"])
    reading = session.scalar(select(OdometerReading))
    assert (reading.km, reading.work_order_id, reading.source) == (
        84_260,
        work_order.id,
        "intake",
    )


@pytest.mark.req("BR-15")
def test_teslim_zamanini_sistem_atar(session, clock, advisor, vehicle):
    work_order = intake(session, clock, advisor, vehicle.id)
    saved = session.get(Intake, work_order.intake_id)
    assert saved.handed_over_at == clock.now() == work_order.opened_at


@pytest.mark.req("FR-07")
def test_gecmisin_ilk_satiri_acilisi_ve_acani_kaydeder(
    session, clock, advisor, vehicle
):
    work_order = intake(session, clock, advisor, vehicle.id)
    row = session.scalar(select(StatusChange))
    assert (row.work_order_id, row.from_status, row.to_status) == (
        work_order.id,
        None,
        "open",
    )
    assert (row.staff_id, row.changed_at) == (advisor.staff_id, clock.now())


@pytest.mark.req("FR-05")
def test_is_emri_numarasi_yil_icinde_sirayla_artar_yeni_yilda_birden_baslar(
    session, clock, advisor
):
    first = intake(session, clock, advisor, make_vehicle(session, clock).id)
    second = intake(session, clock, advisor, make_vehicle(session, clock).id)
    # 22.10.2026 + 71 gün = 01.01.2027 (İstanbul saatiyle)
    clock.advance(timedelta(days=71))
    third = intake(session, clock, advisor, make_vehicle(session, clock).id)
    assert [first.number, second.number, third.number] == [
        "2026-0001",
        "2026-0002",
        "2027-0001",
    ]


@pytest.mark.req("NFR-12")
def test_kabul_fotografinda_konum_bilgisi_kalmaz(session, clock, advisor, vehicle):
    uploads = [PhotoUpload(PhotoAngle(a), jpeg(gps=True)) for a in REQUIRED]
    work_order = intake(session, clock, advisor, vehicle.id, photos=uploads)
    stored = session.scalars(
        select(Photo.data).where(Photo.intake_id == work_order.intake_id)
    ).all()
    assert len(stored) == 4
    for data in stored:
        assert not Image.open(io.BytesIO(data)).getexif()
        assert b"Exif" not in data


@pytest.mark.req("FR-05")
def test_sikayet_cok_satirli_olabilir(session, clock, advisor, vehicle):
    work_order = intake(
        session, clock, advisor, vehicle.id, complaint="Fren sesi.\r\nKlima soğutmuyor."
    )
    saved = session.get(Intake, work_order.intake_id)
    assert saved.complaint == "Fren sesi.\nKlima soğutmuyor."


# --- Km (BR-08) ----------------------------------------------------------------


@pytest.mark.req("BR-08")
@pytest.mark.parametrize("km", [0, 1, MAX_KM - 1, MAX_KM])
def test_ilk_kabulde_km_araligi_kabul_edilir(session, clock, advisor, vehicle, km):
    work_order = intake(session, clock, advisor, vehicle.id, km_in=km)
    assert session.get(Intake, work_order.intake_id).km_in == km


@pytest.mark.req("BR-08")
@pytest.mark.parametrize("km", [-1, MAX_KM + 1, None])
def test_aralik_disindaki_km_reddedilir(session, clock, advisor, vehicle, km):
    with pytest.raises(ValidationError) as info:
        intake(session, clock, advisor, vehicle.id, km_in=km)
    assert info.value.field == "km_in"


def previous_visit(session, clock, advisor, vehicle, km, km_reason=None):
    """Önceki kabul ve iptal: aracın son km'si `km` olur, açık iş emri kalmaz."""
    old = intake(session, clock, advisor, vehicle.id, km_in=km, km_reason=km_reason)
    transition(session, clock, advisor, old.id, Status.CANCELLED, "Deneme iptali")
    clock.advance(timedelta(days=30))


@pytest.mark.req("BR-08")
@pytest.mark.parametrize(
    "km, reason, stored",
    [
        (84_200, None, None),  # son km: gerekçe istenmez
        (84_201, None, None),
        (84_199, "Gösterge değişti", "Gösterge değişti"),  # son km − 1
        (0, "  Gösterge   değişti ", "Gösterge değişti"),
        (84_201, "Gereksiz gerekçe", None),  # düşük değilse saklanmaz
    ],
)
def test_son_kmye_gore_gerekce(session, clock, advisor, vehicle, km, reason, stored):
    previous_visit(session, clock, advisor, vehicle, 84_200)
    work_order = intake(session, clock, advisor, vehicle.id, km_in=km, km_reason=reason)
    assert session.get(Intake, work_order.intake_id).km_reason == stored


@pytest.mark.req("BR-08")
@pytest.mark.parametrize("reason", [None, "", "   ", "x" * 201])
def test_son_kmden_dusuk_kmde_gerekce_zorunlu(session, clock, advisor, vehicle, reason):
    previous_visit(session, clock, advisor, vehicle, 84_200)
    with pytest.raises(ValidationError) as info:
        intake(session, clock, advisor, vehicle.id, km_in=84_199, km_reason=reason)
    assert info.value.field == "km_reason"


@pytest.mark.req("BR-08")
def test_son_km_en_son_okumadir_en_buyuk_okuma_degil(session, clock, advisor, vehicle):
    previous_visit(session, clock, advisor, vehicle, 150_000)
    previous_visit(session, clock, advisor, vehicle, 1_000, "Gösterge değişti")
    work_order = intake(session, clock, advisor, vehicle.id, km_in=1_500)
    assert session.get(Intake, work_order.intake_id).km_reason is None


# --- Fotoğraflar (BR-08, ADR-012) ----------------------------------------------


@pytest.mark.req("BR-08")
@pytest.mark.parametrize(
    "angles",
    [
        (),
        ("rear", "left", "right"),
        ("front", "left", "right"),
        ("front", "rear", "right"),
        ("front", "rear", "left"),
        ("front", "rear"),
        ("left", "right", "damage", "damage"),
    ],
)
def test_zorunlu_aci_eksikse_kaydedilmez(session, clock, advisor, vehicle, angles):
    with pytest.raises(ValidationError) as info:
        intake(session, clock, advisor, vehicle.id, photos=photos(*angles))
    assert info.value.field == "photos"
    assert session.scalar(select(func.count()).select_from(Intake)) == 0


@pytest.mark.req("BR-08")
@pytest.mark.parametrize(
    "extra, field",
    [
        (("front",), "photos"),
        (("finding",), "photos"),
        (("damage",) * 5, "photos.damage"),
    ],
)
def test_aci_tekrari_ve_fazlasi_reddedilir(
    session, clock, advisor, vehicle, extra, field
):
    with pytest.raises(ValidationError) as info:
        intake(session, clock, advisor, vehicle.id, photos=photos(*REQUIRED, *extra))
    assert info.value.field == field


@pytest.mark.req("BR-08")
def test_dort_hasar_fotografi_kabul_edilir(session, clock, advisor, vehicle):
    work_order = intake(
        session, clock, advisor, vehicle.id, photos=photos(*REQUIRED, *["damage"] * 4)
    )
    assert work_order.status == Status.OPEN


@pytest.mark.req("FR-05")
def test_fotograf_olmayan_dosya_acisinin_alaninda_reddedilir(
    session, clock, advisor, vehicle
):
    uploads = photos("front", "rear", "right") + [
        PhotoUpload(PhotoAngle.LEFT, b"%PDF-1.7 fotograf degil")
    ]
    with pytest.raises(ValidationError) as info:
        intake(session, clock, advisor, vehicle.id, photos=uploads)
    assert info.value.field == "photos.left"


# --- Diğer alanlar --------------------------------------------------------------


@pytest.mark.req("FR-05")
@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"complaint": "   "}, "complaint"),
        ({"complaint": "x" * 1001}, "complaint"),
        ({"complaint": "Fren\x00sesi"}, "complaint"),
        ({"handed_over_by": " "}, "handed_over_by"),
        ({"handed_over_by": "x" * 101}, "handed_over_by"),
        ({"declaration_accepted": False}, "declaration_accepted"),
    ],
)
def test_gecersiz_alan_adiyla_reddedilir(
    session, clock, advisor, vehicle, overrides, field
):
    with pytest.raises(ValidationError) as info:
        intake(session, clock, advisor, vehicle.id, **overrides)
    assert info.value.field == field


@pytest.mark.req("FR-05")
@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"complaint": "\x1fFren sesi"}, "complaint"),
        ({"complaint": "Fren sesi\t"}, "complaint"),
        ({"handed_over_by": "Elif\nÖrnek"}, "handed_over_by"),
        ({"handed_over_by": "Elif Örnek\x1f"}, "handed_over_by"),
    ],
)
def test_metnin_denetim_karakteri_kenarda_da_reddedilir(
    session, clock, advisor, vehicle, overrides, field
):
    with pytest.raises(ValidationError) as info:
        intake(session, clock, advisor, vehicle.id, **overrides)
    assert info.value.field == field


@pytest.mark.req("FR-05")
def test_sinirdaki_metinler_kabul_edilir(session, clock, advisor, vehicle):
    work_order = intake(
        session,
        clock,
        advisor,
        vehicle.id,
        complaint="x" * 1000,
        handed_over_by="  Elif   Örnek ",
    )
    saved = session.get(Intake, work_order.intake_id)
    assert (len(saved.complaint), saved.handed_over_by) == (1000, "Elif Örnek")


@pytest.mark.req("FR-05")
def test_olmayan_araca_kabul_acilamaz(session, clock, advisor):
    with pytest.raises(NotFoundError):
        intake(session, clock, advisor, 999)


# --- Araç başına tek açık iş emri (BR-08) ----------------------------------------


@pytest.mark.req("BR-08")
def test_acik_is_emri_varken_ikinci_kabul_acilamaz(session, clock, advisor, vehicle):
    first = intake(session, clock, advisor, vehicle.id)
    with pytest.raises(DuplicateError) as info:
        intake(session, clock, advisor, vehicle.id)
    assert info.value.existing_id == first.id
    assert session.scalar(select(func.count()).select_from(Intake)) == 1


@pytest.mark.req("BR-08")
@pytest.mark.parametrize("status", [Status.DIAGNOSIS, Status.IN_PROGRESS])
def test_islemdeki_is_emri_de_acik_sayilir(session, clock, advisor, vehicle, status):
    first = intake(session, clock, advisor, vehicle.id)
    first.technician_id = make_staff(session, Role.TECHNICIAN).id  # test hazırlığı
    transition(session, clock, advisor, first.id, status)
    with pytest.raises(DuplicateError):
        intake(session, clock, advisor, vehicle.id)


@pytest.mark.req("BR-08")
def test_iptal_edilen_is_emrinden_sonra_yeni_kabul_acilir(
    session, clock, advisor, vehicle
):
    previous_visit(session, clock, advisor, vehicle, 84_200)
    assert intake(session, clock, advisor, vehicle.id).status == Status.OPEN


@pytest.mark.req("BR-08")
def test_es_zamanli_ikinci_kabul_veritabaninda_durur(tmp_path, clock):
    """İki danışman aynı araca aynı anda kabul açar: ikinci yazma dizine takılır.

    B'nin açık iş emri denetimi geçtikten sonra, ilk yazmasından hemen önce A
    kabulünü kaydeder (SQLAlchemy `before_flush` olayı)."""
    engine = make_engine(f"sqlite:///{tmp_path / 'yaris.db'}")
    prepare_database(engine)
    factory = make_session_factory(engine)
    with factory.begin() as setup:
        actor = Actor(make_staff(setup, Role.ADVISOR).id, Role.ADVISOR)
        vehicle_id = make_vehicle(setup, clock).id
    with factory() as a, factory() as b:
        first = []

        @event.listens_for(b, "before_flush")
        def other_advisor_first(*_):
            if not first:
                first.append(intake(a, clock, actor, vehicle_id))
                a.commit()

        with pytest.raises(DuplicateError) as info:
            intake(b, clock, actor, vehicle_id)
        b.rollback()
        assert info.value.existing_id == first[0].id
        assert b.scalar(select(func.count()).select_from(WorkOrder)) == 1
        assert b.scalar(select(func.count()).select_from(Intake)) == 1
    engine.dispose()


@pytest.mark.req("BR-08")
def test_araya_giren_yuksek_km_okumasi_yazma_aninda_gerekce_ister(tmp_path, clock):
    """B'nin km denetimi geçtikten sonra, ilk yazmasından hemen önce A daha yüksek
    km'li bir kabul kaydeder ve iptal eder. B'nin km'si artık son okumadan düşüktür;
    gerekçesiz kayıt durmalıdır."""
    engine = make_engine(f"sqlite:///{tmp_path / 'km.db'}")
    prepare_database(engine)
    factory = make_session_factory(engine)
    with factory.begin() as setup:
        actor = Actor(make_staff(setup, Role.ADVISOR).id, Role.ADVISOR)
        vehicle_id = make_vehicle(setup, clock).id
    with factory() as a, factory() as b:
        raced = []

        @event.listens_for(b, "before_flush")
        def higher_reading_first(*_):
            if not raced:
                raced.append(intake(a, clock, actor, vehicle_id, km_in=90_000))
                transition(a, clock, actor, raced[0].id, Status.CANCELLED, "İptal")
                a.commit()

        with pytest.raises(ValidationError) as info:
            intake(b, clock, actor, vehicle_id, km_in=85_000)
        b.rollback()
        assert info.value.field == "km_reason"
        assert b.scalar(select(func.count()).select_from(Intake)) == 1
    engine.dispose()


# --- Kayıtlı kabulü gösterme ------------------------------------------------------


@pytest.mark.req("FR-05")
def test_kayitli_kabul_fotograflariyla_okunur(session, clock, advisor, vehicle):
    work_order = intake(
        session,
        clock,
        advisor,
        vehicle.id,
        photos=photos("damage", "right", "left", "rear", "front"),
    )
    record = intake_record(session, advisor, work_order.id)
    assert record.work_order.number == "2026-0001"
    assert record.intake.complaint == "Frenlerden ses geliyor."
    assert record.vehicle.id == vehicle.id
    assert record.owner.id == vehicle.customer_id
    assert record.received_by.startswith("Deneme Personel")
    assert [ref.angle for ref in record.photos] == [*REQUIRED, "damage"]


@pytest.mark.req("FR-09")
def test_atanmamis_teknisyen_kabulu_goremez(session, clock, advisor, vehicle):
    work_order = intake(session, clock, advisor, vehicle.id)
    tech = Actor(make_staff(session, Role.TECHNICIAN).id, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        intake_record(session, tech, work_order.id)


def test_olmayan_is_emrinin_kabulu_bulunamaz(session, advisor):
    with pytest.raises(NotFoundError):
        intake_record(session, advisor, 999)


@pytest.mark.req("NFR-04")
def test_teknisyen_kabul_acamaz(session, clock, vehicle):
    tech = Actor(make_staff(session, Role.TECHNICIAN).id, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        intake(session, clock, tech, vehicle.id)


# --- Araç kartı (FR-15, BR-08) -----------------------------------------------------


@pytest.mark.req("BR-08")
def test_arac_karti_son_kmyi_ve_acik_is_emrini_gosterir(
    session, clock, advisor, vehicle
):
    before = vehicle_card(session, advisor, vehicle.id)
    assert (before.last_reading, before.open_work_order) == (None, None)
    work_order = intake(session, clock, advisor, vehicle.id, km_in=84_260)
    card = vehicle_card(session, advisor, vehicle.id)
    assert card.last_reading.km == 84_260
    assert card.open_work_order.id == work_order.id
    transition(session, clock, advisor, work_order.id, Status.CANCELLED, "Vazgeçti")
    assert vehicle_card(session, advisor, vehicle.id).open_work_order is None


# --- Teslim sözü varsayılanı (BR-28) ------------------------------------------


def _promise_setting(session, value):
    session.add(
        ShopSettings(
            id=1,
            name="Deneme Oto Servis",
            phone="2125550000",
            address="Deneme Mah. Örnek Sok. No: 1",
            hourly_rate_kurus=150_000,
            default_vat_rate=20,
            promise_default=value,
        )
    )
    session.flush()


@pytest.mark.req("BR-28")
def test_ayar_yoksa_ya_da_yok_secildiyse_soz_bos_kalir(
    session, clock, advisor, vehicle
):
    assert intake(session, clock, advisor, vehicle.id).promised_at is None
    other = make_vehicle(session, clock)
    _promise_setting(session, "none")
    assert intake(session, clock, advisor, other.id).promised_at is None


@pytest.mark.req("BR-28")
@pytest.mark.parametrize(
    "value, hour_after_open, expected",
    [
        ("same_day_18", 0, datetime(2026, 10, 22, 18, 0)),
        ("same_day_18", 8, datetime(2026, 10, 23, 18, 0)),
        ("same_day_18", 9, datetime(2026, 10, 23, 18, 0)),
        ("next_day_12", 0, datetime(2026, 10, 23, 12, 0)),
        ("next_day_18", 0, datetime(2026, 10, 23, 18, 0)),
        ("next_day_12", 13, datetime(2026, 10, 23, 12, 0)),
    ],
)
def test_kabul_teslim_sozunu_varsayilandan_yazar(
    session, clock, advisor, vehicle, value, hour_after_open, expected
):
    """Saat 10:00'dan başlar; hesaplanan zaman geçmişse ya da şimdiyse bir gün
    sonrası alınır (İstanbul saati)."""
    _promise_setting(session, value)
    clock.advance(timedelta(hours=hour_after_open))
    work_order = intake(session, clock, advisor, vehicle.id)
    assert work_order.promised_at == expected.replace(tzinfo=ISTANBUL)
