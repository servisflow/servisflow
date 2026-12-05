"""Fotoğraf temizleme ve okuma (ADR-012, NFR-05, NFR-12, YN-05, FR-09)."""

import io

import pytest
from factories import make_staff, make_work_order
from PIL import ExifTags, Image, PngImagePlugin
from sqlalchemy import delete, update

from servisflow.repository.models import ApprovalLink, Finding, Photo, WorkOrder
from servisflow.services.access import Actor, Role
from servisflow.services.errors import (
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.photos import (
    MAX_UPLOAD_BYTES,
    photo_bytes,
    photo_bytes_for_link,
    sanitize_image,
)

TEN_MB = 10 * 1024 * 1024  # YN-05


def encode(image, fmt, **save_args):
    out = io.BytesIO()
    image.save(out, format=fmt, **save_args)
    return out.getvalue()


def jpeg_with_gps():
    exif = Image.Exif()
    gps = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps[ExifTags.GPS.GPSLatitudeRef] = "N"
    gps[ExifTags.GPS.GPSLatitude] = (41.0, 0.0, 0.0)
    gps[ExifTags.GPS.GPSLongitudeRef] = "E"
    gps[ExifTags.GPS.GPSLongitude] = (29.0, 0.0, 0.0)
    exif[ExifTags.Base.Make] = "Deneme"
    return encode(Image.new("RGB", (64, 48), "red"), "JPEG", exif=exif)


def opened(data):
    return Image.open(io.BytesIO(data))


@pytest.mark.req("NFR-12")
def test_konum_bilgisi_silinir():
    data = jpeg_with_gps()
    assert opened(data).getexif().get_ifd(ExifTags.IFD.GPSInfo)

    clean = sanitize_image(data)

    assert not opened(clean).getexif().get_ifd(ExifTags.IFD.GPSInfo)
    assert not opened(clean).getexif()
    assert b"Exif" not in clean


def segments(jpeg):
    """JPEG'in görüntü verisinden önceki bölümleri: (işaret, içerik) çiftleri."""
    found, i = [], 2
    while jpeg[i] == 0xFF and jpeg[i + 1] != 0xDA:
        length = int.from_bytes(jpeg[i + 2 : i + 4], "big")
        found.append((jpeg[i + 1], jpeg[i + 4 : i + 2 + length]))
        i += 2 + length
    return found


def segment(marker, body):
    return bytes([0xFF, marker]) + (len(body) + 2).to_bytes(2, "big") + body


def jpeg_with_every_metadata():
    """Yorum, EXIF (konum), ICC, XMP ve Photoshop (IPTC) bölümleri taşıyan JPEG."""
    data = encode(
        Image.new("RGB", (32, 24), "red"),
        "JPEG",
        exif=opened(jpeg_with_gps()).getexif(),
        icc_profile=b"ICC sahte profil" * 4,
        comment=b"Konum 41N 29E sahibi 0555",
    )
    extra = segment(0xE1, b"http://ns.adobe.com/xap/1.0/\0<x:xmpmeta/>")
    extra += segment(0xED, b"Photoshop 3.0\08BIM gizli")
    return data[:2] + extra + data[2:]


def png_with_text():
    info = PngImagePlugin.PngInfo()
    info.add_text("Author", "Elif Örnek")
    info.add_itxt("GPS", "41N 29E")
    return encode(Image.new("RGB", (8, 8), "blue"), "PNG", pnginfo=info)


@pytest.mark.req("NFR-12")
@pytest.mark.parametrize(
    "data", [jpeg_with_every_metadata(), png_with_text()], ids=["jpeg", "png"]
)
def test_ciktida_hicbir_meta_veri_bolumu_kalmaz(data):
    """ADR-012: saklanan fotoğrafta yalnız JFIF başlığı ve görüntü verisi kalır."""
    clean = sanitize_image(data)

    markers = [marker for marker, _ in segments(clean)]
    assert not [m for m in markers if m == 0xFE or (0xE1 <= m <= 0xEF)]
    app0 = [body for marker, body in segments(clean) if marker == 0xE0]
    assert len(app0) == 1 and app0[0].startswith(b"JFIF\0") and len(app0[0]) == 14
    assert not opened(clean).info.keys() - {
        "jfif",
        "jfif_version",
        "jfif_unit",
        "jfif_density",
        "dpi",
    }


@pytest.mark.req("FR-05")
@pytest.mark.parametrize(
    "data",
    [
        b"%PDF-1.7 bu bir fotograf degil",
        encode(Image.new("RGB", (8, 8)), "GIF"),
        encode(Image.new("RGB", (8, 8)), "BMP"),
        jpeg_with_gps()[:200],
        b"",
    ],
    ids=["pdf-jpg-uzantili", "gif", "bmp", "yarim-jpeg", "bos"],
)
def test_turu_icerikten_denetlenir(data):
    with pytest.raises(ValidationError):
        sanitize_image(data)


def padded_jpeg(size):
    data = encode(Image.new("RGB", (16, 16), "blue"), "JPEG")
    return data + b"\0" * (size - len(data))


@pytest.mark.req("FR-05")
def test_sinirdaki_dosya_kabul_edilir():
    assert MAX_UPLOAD_BYTES == TEN_MB
    assert opened(sanitize_image(padded_jpeg(TEN_MB))).format == "JPEG"


@pytest.mark.req("FR-05")
def test_sinirdan_1_bayt_buyuk_dosya_reddedilir():
    with pytest.raises(ValidationError):
        sanitize_image(padded_jpeg(TEN_MB + 1))


@pytest.mark.req("FR-05")
@pytest.mark.filterwarnings("ignore::PIL.Image.DecompressionBombWarning")
@pytest.mark.parametrize("edge", [10_000, 14_000])
def test_acilinca_buyuyen_dosya_reddedilir(edge):
    with pytest.raises(ValidationError):
        sanitize_image(encode(Image.new("1", (edge, edge)), "PNG"))


@pytest.mark.req("FR-05")
def test_en_uzun_kenar_2048e_kuculur():
    clean = opened(sanitize_image(encode(Image.new("RGB", (4096, 1024)), "PNG")))
    assert clean.size == (2048, 512)
    assert clean.format == "JPEG"


@pytest.mark.req("FR-05")
def test_kucuk_fotograf_buyutulmez():
    assert opened(sanitize_image(encode(Image.new("RGB", (40, 20)), "PNG"))).size == (
        40,
        20,
    )


@pytest.mark.req("FR-05")
def test_exif_yonune_gore_dondurulur():
    exif = Image.Exif()
    exif[ExifTags.Base.Orientation] = 6
    data = encode(Image.new("RGB", (40, 20)), "JPEG", exif=exif)
    assert opened(sanitize_image(data)).size == (20, 40)


@pytest.mark.req("FR-05")
def test_saydam_png_jpeg_olur():
    clean = opened(sanitize_image(encode(Image.new("RGBA", (8, 8)), "PNG")))
    assert (clean.format, clean.mode) == ("JPEG", "RGB")


@pytest.fixture
def setup(session, clock):
    advisor = make_staff(session, Role.ADVISOR)
    tech = make_staff(session, Role.TECHNICIAN)
    # Önce başka bir iş emri: kabul ve bulgu kimlikleri çakışmasın.
    make_work_order(session, clock, advisor)
    work_order = make_work_order(session, clock, advisor, technician=tech)
    finding = Finding(
        work_order_id=work_order.id,
        technician_id=tech.id,
        color="urgent",
        note="Ön balata bitmiş.",
        created_at=clock.now(),
    )
    session.add(finding)
    session.flush()
    intake_photo = Photo(
        intake_id=work_order.intake_id,
        angle="front",
        data=b"on",
        size_bytes=2,
        created_at=clock.now(),
    )
    finding_photo = Photo(
        finding_id=finding.id,
        angle="finding",
        data=b"bulgu",
        size_bytes=5,
        created_at=clock.now(),
    )
    link = ApprovalLink(
        work_order_id=work_order.id, token="a" * 43, created_at=clock.now()
    )
    session.add_all([intake_photo, finding_photo, link])
    session.flush()
    return {
        "advisor": Actor(advisor.id, Role.ADVISOR),
        "tech": Actor(tech.id, Role.TECHNICIAN),
        "work_order": work_order,
        "photos": (intake_photo, finding_photo),
        "token": link.token,
    }


@pytest.mark.req("NFR-12")
@pytest.mark.parametrize("who", ["advisor", "tech"])
@pytest.mark.parametrize("index", [0, 1], ids=["kabul", "bulgu"])
def test_yetkili_personel_fotografi_okur(session, setup, who, index):
    photo = setup["photos"][index]
    assert photo_bytes(session, setup[who], photo.id) == photo.data


@pytest.mark.req("FR-09")
@pytest.mark.parametrize("index", [0, 1], ids=["kabul", "bulgu"])
def test_baska_teknisyen_fotografi_okuyamaz(session, setup, index):
    other = make_staff(session, Role.TECHNICIAN)
    with pytest.raises(PermissionDeniedError):
        photo_bytes(
            session, Actor(other.id, Role.TECHNICIAN), setup["photos"][index].id
        )


def test_olmayan_fotograf(session, setup):
    with pytest.raises(NotFoundError):
        photo_bytes(session, setup["advisor"], 999)


def test_is_emri_acilmamis_kabulun_fotografi_bulunamaz(session, clock, setup):
    """Kabul ve iş emri tek işlemde yazılır; yarım kalmış kabul gösterilmez."""
    intake_id = make_work_order(session, clock).intake_id
    session.execute(delete(WorkOrder).where(WorkOrder.intake_id == intake_id))
    photo = Photo(
        intake_id=intake_id,
        angle="front",
        data=b"x",
        size_bytes=1,
        created_at=clock.now(),
    )
    session.add(photo)
    session.flush()
    with pytest.raises(NotFoundError):
        photo_bytes(session, setup["advisor"], photo.id)


@pytest.mark.req("NFR-12")
@pytest.mark.parametrize("index", [0, 1], ids=["kabul", "bulgu"])
def test_link_kendi_is_emrinin_fotografini_okur(session, setup, index):
    photo = setup["photos"][index]
    assert photo_bytes_for_link(session, setup["token"], photo.id) == photo.data


def _close(session, clock, work_order):
    session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == work_order.id)
        .values(status="delivered", closed_at=clock.now())
    )


@pytest.mark.req("NFR-05")
def test_gecersiz_kapanmis_ve_baska_is_emrine_ait_link_ayni_yaniti_alir(
    session, clock, setup
):
    photo_id = setup["photos"][0].id
    other_photo = Photo(
        intake_id=make_work_order(session, clock).intake_id,
        angle="front",
        data=b"baska",
        size_bytes=5,
        created_at=clock.now(),
    )
    session.add(other_photo)
    session.flush()

    messages = []
    attempts = [
        ("b" * 43, photo_id),
        (setup["token"], 999),
        (setup["token"], other_photo.id),
    ]
    for token, pid in attempts:
        with pytest.raises(NotFoundError) as info:
            photo_bytes_for_link(session, token, pid)
        messages.append(str(info.value))
    _close(session, clock, setup["work_order"])
    with pytest.raises(NotFoundError) as info:
        photo_bytes_for_link(session, setup["token"], photo_id)
    messages.append(str(info.value))

    assert len(set(messages)) == 1
