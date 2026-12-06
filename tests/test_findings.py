"""Bulgu kaydı (UC-05; FR-10, BR-13, KT-2, NFR-04, NFR-12).

KT-2'nin her hücresi aşağıdaki tablodan denenir; beklenen sonuç
gereksinimlerdeki karar tablosundan elle yazıldı. Fotoğraflar sentetiktir.
"""

import io
from decimal import Decimal

import pytest
from factories import make_staff, make_work_order
from PIL import ExifTags, Image
from sqlalchemy import func, select, update

from servisflow.repository.codes import LineKind
from servisflow.repository.models import (
    Finding,
    LineItem,
    Photo,
    ShopSettings,
    WorkOrder,
)
from servisflow.services.access import Actor, Role
from servisflow.services.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.findings import NOTE_INVALID, add_finding, finding_views
from servisflow.services.workflow import Status
from servisflow.services.workorders import (
    LineInput,
    ProposalInput,
    change_status,
    propose_line,
    update_line,
    work_order_view,
)

NOTE = "Ön balatalar 2 mm kaldı."


def jpeg(gps=False):
    exif = Image.Exif()
    if gps:
        info = exif.get_ifd(ExifTags.IFD.GPSInfo)
        info[ExifTags.GPS.GPSLatitudeRef] = "N"
        info[ExifTags.GPS.GPSLatitude] = (41.0, 0.0, 0.0)
    out = io.BytesIO()
    Image.new("RGB", (32, 24), "gray").save(out, format="JPEG", exif=exif)
    return out.getvalue()


class CountingStream(io.BytesIO):
    """Yüklenen dosya gibi davranır; servisin kaç bayt okuduğunu sayar."""

    def __init__(self, data=None):
        super().__init__(jpeg() if data is None else data)
        self.bytes_read = 0

    def read(self, size=-1):
        chunk = super().read(size)
        self.bytes_read += len(chunk)
        return chunk


@pytest.fixture
def people(session):
    return {
        "advisor": make_staff(session, Role.ADVISOR),
        "technician": make_staff(session, Role.TECHNICIAN),
        "other": make_staff(session, Role.TECHNICIAN),
    }


@pytest.fixture
def tech(people):
    return Actor(people["technician"].id, Role.TECHNICIAN)


@pytest.fixture
def advisor(people):
    return Actor(people["advisor"].id, Role.ADVISOR)


@pytest.fixture
def work_order(session, clock, people):
    """Teknisyene atanmış, Teşhis'teki iş emri."""
    work_order = make_work_order(
        session, clock, people["advisor"], people["technician"]
    )
    put_in(session, work_order, Status.DIAGNOSIS)
    return work_order


def put_in(session, work_order, status):
    """Test hazırlığı: iş emrini doğrudan istenen duruma koyar."""
    closed = status in (Status.DELIVERED, Status.CANCELLED)
    session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == work_order.id)
        .values(
            status=status,
            closed_at=work_order.opened_at if closed else None,
            cancel_reason="Müşteri vazgeçti." if status == Status.CANCELLED else None,
        )
    )
    session.refresh(work_order)


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


# --- KT-2: renk × not × fotoğraf (BR-13) ---------------------------------------

# (renk, not, fotoğraf sayısı, hatalı alan; None: kaydedilir). KT-2 kural 1:
# yeşilde not ve fotoğraf aranmaz; kural 2–5: sarı ve kırmızıda ikisi de gerekir.
KT2 = [
    ("ok", None, 0, None),
    ("ok", NOTE, 0, None),
    ("ok", None, 1, None),
    ("ok", NOTE, 1, None),
    *[
        row
        for color in ("soon", "urgent")
        for row in (
            (color, NOTE, 1, None),
            (color, NOTE, 0, "photos"),
            (color, None, 1, "note"),
            (color, None, 0, "note"),
        )
    ],
]


@pytest.mark.req("BR-13")
@pytest.mark.req("FR-10")
@pytest.mark.parametrize("color, note, photos, field", KT2)
def test_kt2_her_hucresi(session, clock, tech, work_order, color, note, photos, field):
    args = (session, clock, tech, work_order.id, color, note, [jpeg()] * photos)
    if field is None:
        finding = add_finding(*args)
        assert (finding.color, finding.note) == (color, note)
        assert count(session, Photo) == photos
    else:
        with pytest.raises(ValidationError) as info:
            add_finding(*args)
        assert info.value.field == field
        assert count(session, Finding) == 0


@pytest.mark.req("BR-13")
@pytest.mark.parametrize("note", ["", "   ", "\n"])
def test_bos_not_not_yok_sayilir(session, clock, tech, work_order, note):
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, "urgent", note, [jpeg()])
    assert info.value.field == "note"
    assert add_finding(session, clock, tech, work_order.id, "ok", note, []).note is None


@pytest.mark.req("BR-13")
@pytest.mark.parametrize("color", [None, "", "red", "OK", "ok\0"])
def test_renk_zorunludur(session, clock, tech, work_order, color):
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, color, NOTE, [jpeg()])
    assert info.value.field == "color"


# --- Not ve fotoğraf sınırları (YN-05, YN-06, ADR-012) --------------------------


@pytest.mark.req("FR-10")
def test_not_500_karakter_cok_satirli_olabilir(session, clock, tech, work_order):
    note = "a\r\n" + "b" * 497
    finding = add_finding(session, clock, tech, work_order.id, "soon", note, [jpeg()])
    assert finding.note == "a\n" + "b" * 497
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, "soon", "b" * 501, [jpeg()])
    assert info.value.field == "note"


@pytest.mark.req("FR-10")
@pytest.mark.parametrize("color", ["soon", "urgent"])
def test_uzun_not_uzunluk_mesajini_alir(session, clock, tech, work_order, color):
    """Sarı ve kırmızıda not yazılmış ama uzun; "zorunludur" mesajı yanıltır."""
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, color, "b" * 501, [jpeg()])
    assert (info.value.field, str(info.value)) == ("note", NOTE_INVALID)


@pytest.mark.req("FR-10")
@pytest.mark.parametrize("note", ["Balata\0bitti", "Balata\x1bbitti"])
def test_notta_denetim_karakteri_reddedilir(session, clock, tech, work_order, note):
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, "ok", note, [])
    assert info.value.field == "note"


@pytest.mark.req("FR-10")
def test_bulguya_en_fazla_5_fotograf(session, clock, tech, work_order):
    add_finding(session, clock, tech, work_order.id, "ok", None, [jpeg()] * 5)
    streams = [CountingStream() for _ in range(6)]
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, "ok", None, streams)
    assert info.value.field == "photos"
    assert sum(s.bytes_read for s in streams) == 0


@pytest.mark.req("NFR-12")
def test_fotograf_temizlenir_konum_kalmaz(session, clock, tech, work_order):
    add_finding(session, clock, tech, work_order.id, "soon", NOTE, [jpeg(gps=True)])
    photo = session.scalar(select(Photo))
    assert photo.angle == "finding"
    assert photo.size_bytes == len(photo.data)
    assert not Image.open(io.BytesIO(photo.data)).getexif()


@pytest.mark.req("FR-10")
def test_fotograf_olmayan_dosya_reddedilir_hicbir_sey_yazilmaz(
    session, clock, tech, work_order
):
    fake = b"<svg xmlns='http://www.w3.org/2000/svg'/>"
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, "soon", NOTE, [jpeg(), fake])
    assert info.value.field == "photos"
    assert count(session, Finding) == 0
    assert count(session, Photo) == 0


# --- Yetki ve durum (NFR-04, FR-09) ---------------------------------------------


@pytest.mark.req("NFR-04")
def test_baska_teknisyen_bulgu_ekleyemez_fotograflar_okunmaz(
    session, clock, people, work_order
):
    other = Actor(people["other"].id, Role.TECHNICIAN)
    streams = [CountingStream()]
    with pytest.raises(PermissionDeniedError):
        add_finding(session, clock, other, work_order.id, "soon", NOTE, streams)
    assert streams[0].bytes_read == 0


@pytest.mark.req("NFR-04")
def test_danisman_her_is_emrine_bulgu_ekler(session, clock, people, work_order):
    advisor = Actor(people["advisor"].id, Role.ADVISOR)
    add_finding(session, clock, advisor, work_order.id, "ok", None, [])
    (view,) = finding_views(session, work_order.id)
    assert view.staff_name == people["advisor"].full_name


@pytest.mark.req("FR-10")
@pytest.mark.parametrize(
    "status, allowed",
    [
        (Status.OPEN, False),
        (Status.DIAGNOSIS, True),
        (Status.AWAITING_APPROVAL, False),
        (Status.IN_PROGRESS, True),
        (Status.AWAITING_PARTS, False),
        (Status.READY, False),
        (Status.DELIVERED, False),
        (Status.CANCELLED, False),
    ],
)
def test_bulgu_teshis_ve_islemde_eklenir(
    session, clock, tech, work_order, status, allowed
):
    put_in(session, work_order, status)
    stream = CountingStream()
    if allowed:
        add_finding(session, clock, tech, work_order.id, "soon", NOTE, [stream])
        assert count(session, Finding) == 1
    else:
        with pytest.raises(ConflictError):
            add_finding(session, clock, tech, work_order.id, "soon", NOTE, [stream])
        assert stream.bytes_read == 0


def test_olmayan_is_emrine_bulgu(session, clock, tech):
    with pytest.raises(NotFoundError):
        add_finding(session, clock, tech, 999, "ok", None, [])


@pytest.mark.req("FR-10")
def test_bulgular_kayit_sirasiyla_fotograflariyla_okunur(
    session, clock, tech, people, work_order
):
    first = add_finding(session, clock, tech, work_order.id, "ok", None, [])
    second = add_finding(
        session, clock, tech, work_order.id, "urgent", NOTE, [jpeg(), jpeg()]
    )
    views = finding_views(session, work_order.id)
    assert [v.id for v in views] == [first.id, second.id]
    assert [len(v.photo_ids) for v in views] == [0, 2]
    assert views[1].color == "urgent"
    assert views[1].staff_name == people["technician"].full_name
    assert views[1].created_at == clock.now()


# --- Bulguya bağlı fiyatsız kalem önerisi (FR-10, BR-09) ------------------------


def labor(hours="1.5", description="Fren diski değişimi"):
    return ProposalInput(LineKind.LABOR, description, Decimal(hours))


def part(quantity="2", unit="adet", name="Ön fren diski"):
    return ProposalInput(LineKind.PART, name, Decimal(quantity), unit)


@pytest.fixture
def finding(session, clock, tech, work_order):
    return add_finding(session, clock, tech, work_order.id, "urgent", NOTE, [jpeg()])


@pytest.mark.req("FR-10")
@pytest.mark.req("BR-09")
@pytest.mark.parametrize(
    "proposal, stored",
    [
        (labor(), ("labor", "Fren diski değişimi", 150, "saat")),
        (part(), ("part", "Ön fren diski", 200, "adet")),
    ],
)
def test_oneri_fiyatsiz_ve_onerildi_baslar(
    session, clock, tech, finding, proposal, stored
):
    line = propose_line(session, clock, tech, finding.id, proposal)
    assert (line.kind, line.description, line.quantity_x100, line.unit) == stored
    assert line.finding_id == finding.id
    assert line.work_order_id == finding.work_order_id
    assert line.unit_price_kurus is None
    assert (line.approval_status, line.approval_channel) == ("proposed", None)


@pytest.mark.req("BR-03")
def test_onerinin_kdv_orani_servis_varsayilanidir(session, clock, tech, finding):
    assert propose_line(session, clock, tech, finding.id, labor()).vat_rate == 20
    session.add(
        ShopSettings(
            name="Deneme Oto",
            phone="2125550000",
            address="Deneme Mah. 1",
            hourly_rate_kurus=150_000,
            default_vat_rate=10,
        )
    )
    assert propose_line(session, clock, tech, finding.id, labor()).vat_rate == 10


@pytest.mark.req("FR-10")
@pytest.mark.parametrize(
    "proposal, field",
    [
        (labor(description="  "), "description"),
        (labor(description="Disk\0tornalama"), "description"),
        (labor(description="a" * 201), "description"),
        (ProposalInput(LineKind.LABOR, "Disk tornalama", None), "quantity"),
        (labor(hours="100.01"), "quantity"),
        (labor(hours="0"), "quantity"),
        (part(quantity="1000.01"), "quantity"),
        (part(quantity="0.001"), "quantity"),
        (part(unit=" "), "unit"),
        (part(unit="adet\x1b"), "unit"),
    ],
)
def test_oneri_alan_hatasi(session, clock, tech, finding, proposal, field):
    with pytest.raises(ValidationError) as info:
        propose_line(session, clock, tech, finding.id, proposal)
    assert info.value.field == field
    assert count(session, LineItem) == 0


# Python'da boşluk sayılan denetim karakterleri; boşluk teke indirilmeden önce
# denetlenmezse boşluğa döner ya da kaybolur.
SPACE_CONTROLS = ["\n", "\t", "\r", "\x0b", "\x1f", "\x85"]


@pytest.mark.req("FR-10")
@pytest.mark.xfail(strict=True, reason="boşluk teke indirilip sonra denetleniyor")
@pytest.mark.parametrize("char", SPACE_CONTROLS)
@pytest.mark.parametrize(
    "make, field",
    [
        (lambda c: labor(description=f"Disk{c}tornalama"), "description"),
        (lambda c: part(name=f"{c}Ön fren diski"), "description"),
        (lambda c: part(unit=f"adet{c}"), "unit"),
    ],
)
def test_oneri_metni_bosluk_turu_denetim_karakteri_tasimaz(
    session, clock, tech, finding, make, field, char
):
    with pytest.raises(ValidationError) as info:
        propose_line(session, clock, tech, finding.id, make(char))
    assert info.value.field == field
    assert count(session, LineItem) == 0


@pytest.mark.req("BR-13")
@pytest.mark.xfail(strict=True, reason="not boşluğu atılıp sonra denetleniyor")
@pytest.mark.parametrize(
    "color, note",
    [("ok", "\r"), ("ok", "\x1f"), ("urgent", "\x1fbalata"), ("soon", "balata\t")],
)
def test_notun_kenarindaki_denetim_karakteri_reddedilir(
    session, clock, tech, work_order, color, note
):
    with pytest.raises(ValidationError) as info:
        add_finding(session, clock, tech, work_order.id, color, note, [jpeg()])
    assert info.value.field == "note"
    assert count(session, Finding) == 0


@pytest.mark.req("BR-02")
def test_oneri_sinirdaki_degerleri_kabul_eder(session, clock, tech, finding):
    assert propose_line(session, clock, tech, finding.id, labor("100")).quantity_x100
    line = propose_line(session, clock, tech, finding.id, part("1000"))
    assert line.quantity_x100 == 100_000


@pytest.mark.req("NFR-04")
def test_baska_teknisyen_oneri_yapamaz(session, clock, people, finding):
    other = Actor(people["other"].id, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        propose_line(session, clock, other, finding.id, labor())


@pytest.mark.req("FR-10")
@pytest.mark.parametrize(
    "status",
    [Status.OPEN, Status.AWAITING_APPROVAL, Status.AWAITING_PARTS, Status.READY],
)
def test_oneri_teshis_ve_islemde_yapilir(
    session, clock, tech, work_order, finding, status
):
    put_in(session, work_order, status)
    with pytest.raises(ConflictError):
        propose_line(session, clock, tech, finding.id, labor())


def test_olmayan_bulguya_oneri(session, clock, tech):
    with pytest.raises(NotFoundError):
        propose_line(session, clock, tech, 999, labor())


@pytest.mark.req("FR-10")
def test_oneri_danismanin_is_emrinde_fiyatsiz_gorunur_ve_fiyatlanir(
    session, clock, tech, advisor, finding
):
    line = propose_line(session, clock, tech, finding.id, part())
    view = work_order_view(session, clock, advisor, finding.work_order_id)
    (shown,) = view.lines
    assert (shown.line.id, shown.amounts) == (line.id, None)
    assert view.totals.unpriced == 1
    priced = LineInput(
        LineKind.PART, "Ön fren diski", Decimal("2"), Decimal("1800"), 20, "adet"
    )
    update_line(session, advisor, line.id, priced)
    assert (line.unit_price_kurus, line.finding_id) == (180_000, finding.id)
    assert line.approval_status == "proposed"


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    "source, target",
    [
        (Status.DIAGNOSIS, Status.IN_PROGRESS),  # "Ek iş yok" (YN-02)
        (Status.IN_PROGRESS, Status.READY),  # "İşler bitti" (UC-05 5b)
    ],
)
def test_onerilen_kalem_varken_teknisyen_ilerletemez(
    session, clock, tech, work_order, finding, source, target
):
    put_in(session, work_order, source)
    propose_line(session, clock, tech, finding.id, labor())
    with pytest.raises(ConflictError):
        change_status(session, clock, tech, work_order.id, target)
    assert work_order.status == source
