"""UC-03 API yolları: kabul (multipart), kayıtlı kabul, fotoğraf okuma.

ADR-007 (hata gövdesi), ADR-009 (rol), ADR-012 (fotoğraf), ADR-016 (CSRF);
FR-05, BR-08, BR-15. Fotoğraflar ve kişiler sentetiktir (NFR-12).
"""

import io

import pytest
from factories import make_staff, make_vehicle
from fastapi import UploadFile
from fastapi.testclient import TestClient
from sqlalchemy import select
from PIL import ExifTags, Image

from servisflow.api import intake as api_intake
from servisflow.api.app import build_app
from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.repository.models import Staff
from servisflow.services.access import Actor, Role
from servisflow.services.auth import hash_password
from servisflow.services.errors import PermissionDeniedError, ValidationError
from servisflow.services.workflow import Status, transition

PAROLA = "dogru-parola-123"
PAROLA_OZETI = hash_password(PAROLA)  # Argon2id yavaştır; bir kez hesaplanır
TEN_MB = 10 * 1024 * 1024  # YN-05
VEHICLE = {
    "plate": "34 ABC 123",
    "brand": "Fiat",
    "model": "Egea",
    "owner": {
        "full_name": "Elif Örnek",
        "phone": "0555 000 00 01",
        "kind": "person",
        "contact_consent": True,
    },
}
FORM = {
    "km_in": "84260",
    "complaint": "Frenlerden ses geliyor.",
    "handed_over_by": "Elif Örnek",
    "declaration_accepted": "true",
}


def jpeg_with_gps():
    exif = Image.Exif()
    gps = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps[ExifTags.GPS.GPSLatitudeRef] = "N"
    gps[ExifTags.GPS.GPSLatitude] = (41.0, 0.0, 0.0)
    out = io.BytesIO()
    Image.new("RGB", (40, 30), "gray").save(out, format="JPEG", exif=exif)
    return out.getvalue()


JPEG = jpeg_with_gps()


def files(*names, data=JPEG):
    return [(name, (f"{name}.jpg", data, "image/jpeg")) for name in names]


REQUIRED = ("photo_front", "photo_rear", "photo_left", "photo_right")


@pytest.fixture
def factory(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'api.db'}")
    prepare_database(engine)
    factory = make_session_factory(engine)
    with factory.begin() as session:
        for username, role in (("danisman", Role.ADVISOR), ("usta", Role.TECHNICIAN)):
            make_staff(session, role, password_hash=PAROLA_OZETI).username = username
    yield factory
    engine.dispose()


@pytest.fixture
def client(factory, clock):
    return TestClient(build_app(factory, clock, None), base_url="https://testserver")


def login(client, username="danisman"):
    response = client.post(
        "/api/auth/login", json={"username": username, "password": PAROLA}
    )
    assert response.status_code == 200
    return {"X-CSRF-Token": client.cookies["sf_csrf"]}


@pytest.fixture
def headers(client):
    return login(client)


@pytest.fixture
def vehicle_id(client, headers):
    return client.post("/api/vehicles", json=VEHICLE, headers=headers).json()["id"]


def take_in(client, headers, vehicle_id, form=None, uploads=None):
    return client.post(
        f"/api/vehicles/{vehicle_id}/intakes",
        data=FORM if form is None else form,
        files=files(*REQUIRED, "photo_damage") if uploads is None else uploads,
        headers=headers,
    )


@pytest.mark.req("FR-05")
def test_kabul_201_ve_acik_is_emri_doner_kayit_salt_okunur_gorunur(
    client, headers, vehicle_id, clock
):
    response = take_in(client, headers, vehicle_id)
    assert response.status_code == 201
    created = response.json()
    assert created["number"] == "2026-0001"

    record = client.get(f"/api/work-orders/{created['work_order_id']}/intake").json()
    assert record["status"] == "open"
    assert (record["plate"], record["vehicle_id"]) == ("34 ABC 123", vehicle_id)
    assert (record["km_in"], record["km_reason"]) == (84_260, None)
    assert record["handed_over_by"] == "Elif Örnek"
    assert record["owner_name"] == "Elif Örnek"
    assert [photo["angle"] for photo in record["photos"]] == [
        "front",
        "rear",
        "left",
        "right",
        "damage",
    ]


@pytest.mark.req("BR-15")
def test_teslim_zamanini_istemci_belirleyemez(client, headers, vehicle_id, clock):
    form = {**FORM, "handed_over_at": "2020-01-01T00:00:00Z"}
    created = take_in(client, headers, vehicle_id, form=form).json()
    record = client.get(f"/api/work-orders/{created['work_order_id']}/intake").json()
    assert record["handed_over_at"] == clock.now().isoformat().replace("+00:00", "Z")


@pytest.mark.req("NFR-12")
def test_fotograf_yetkili_personele_meta_verisiz_ve_saklanmadan_doner(
    client, headers, vehicle_id
):
    created = take_in(client, headers, vehicle_id).json()
    record = client.get(f"/api/work-orders/{created['work_order_id']}/intake").json()
    response = client.get(f"/api/photos/{record['photos'][0]['id']}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "private, no-store"
    image = Image.open(io.BytesIO(response.content))
    assert image.format == "JPEG" and not image.getexif()


@pytest.mark.req("BR-08")
def test_arac_karti_acik_is_emrini_ve_son_kmyi_gosterir(client, headers, vehicle_id):
    created = take_in(client, headers, vehicle_id).json()
    card = client.get(f"/api/vehicles/{vehicle_id}").json()
    assert card["open_work_order"] == {
        "id": created["work_order_id"],
        "number": "2026-0001",
    }
    assert card["last_reading"]["km"] == 84_260
    assert [row["number"] for row in card["work_orders"]] == ["2026-0001"]


@pytest.mark.req("BR-08")
def test_acik_is_emri_varken_ikinci_kabul_409_ve_is_emri_kimligi(
    client, headers, vehicle_id
):
    first = take_in(client, headers, vehicle_id).json()["work_order_id"]
    response = take_in(client, headers, vehicle_id)
    assert response.status_code == 409
    body = response.json()
    assert (body["field"], body["existing_id"]) == ("vehicle_id", first)


@pytest.mark.req("BR-08")
@pytest.mark.parametrize(
    "form, uploads, field",
    [
        ({**FORM, "km_in": ""}, None, "km_in"),
        ({**FORM, "km_in": "2000001"}, None, "km_in"),
        ({**FORM, "complaint": " "}, None, "complaint"),
        ({**FORM, "declaration_accepted": "false"}, None, "declaration_accepted"),
        (FORM, files("photo_front", "photo_rear", "photo_left"), "photos"),
        (FORM, files(*REQUIRED, *["photo_damage"] * 5), "photos.damage"),
        (
            FORM,
            files(*REQUIRED[:3]) + files("photo_right", data=b"%PDF-1.7 degil"),
            "photos.right",
        ),
    ],
    ids=["km-bos", "km-ust", "sikayet", "beyan", "aci-eksik", "hasar-fazla", "pdf"],
)
def test_gecersiz_alan_400_ve_alan_adiyla_doner(
    client, headers, vehicle_id, form, uploads, field
):
    response = take_in(client, headers, vehicle_id, form=form, uploads=uploads)
    assert response.status_code == 400
    assert response.json()["field"] == field
    assert client.get(f"/api/vehicles/{vehicle_id}").json()["work_orders"] == []


def cancel_after_visit(client, headers, vehicle_id, factory, clock):
    """84.260 km'lik geçmiş ziyaret; iptal edilir, son okuma kalır."""
    created = take_in(client, headers, vehicle_id).json()
    with factory.begin() as session:
        staff = session.scalar(select(Staff).where(Staff.username == "danisman"))
        actor = Actor(staff.id, Role.ADVISOR)
        transition(
            session, clock, actor, created["work_order_id"], Status.CANCELLED, "İptal"
        )


@pytest.mark.req("BR-08")
@pytest.mark.parametrize(
    "reason, status",
    [(" " + "a" * 200 + " ", 201), ("a" * 201, 400)],
    ids=["200-bosluklu", "201"],
)
def test_dusuk_km_gerekcesi_200_karakter_siniri_alan_hatasiyla(
    client, headers, vehicle_id, factory, clock, reason, status
):
    cancel_after_visit(client, headers, vehicle_id, factory, clock)
    form = {**FORM, "km_in": "84000", "km_reason": reason}
    response = take_in(client, headers, vehicle_id, form=form)
    assert response.status_code == status
    if status == 400:
        assert response.json()["field"] == "km_reason"


@pytest.mark.req("FR-05")
def test_sinirdan_buyuk_fotograf_400(client, headers, vehicle_id):
    big = JPEG + b"\0" * (TEN_MB + 1 - len(JPEG))
    uploads = files(*REQUIRED[1:]) + files("photo_front", data=big)
    response = take_in(client, headers, vehicle_id, uploads=uploads)
    assert response.status_code == 400
    assert response.json()["field"] == "photos.front"


@pytest.mark.req("BR-08")
@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_kayitli_kabul_degistirilemez(client, headers, vehicle_id, method):
    created = take_in(client, headers, vehicle_id).json()
    path = f"/api/work-orders/{created['work_order_id']}/intake"
    response = client.request(method, path, json={"km_in": 1}, headers=headers)
    assert response.status_code == 405
    assert client.get(path).json()["km_in"] == 84_260


@pytest.mark.req("NFR-04")
def test_teknisyen_kabul_acamaz_atanmadigi_kabulu_ve_fotografi_goremez(
    client, headers, vehicle_id
):
    created = take_in(client, headers, vehicle_id).json()
    record = client.get(f"/api/work-orders/{created['work_order_id']}/intake").json()
    tech = login(client, "usta")
    assert take_in(client, tech, vehicle_id).status_code == 403
    path = f"/api/work-orders/{created['work_order_id']}/intake"
    assert client.get(path).status_code == 403
    assert client.get(f"/api/photos/{record['photos'][0]['id']}").status_code == 403


def test_olmayan_arac_ve_fotograf_404(client, headers):
    assert take_in(client, headers, 999).status_code == 404
    assert client.get("/api/photos/999").status_code == 404


# --- Yüklenen dosyaların okunması (ADR-012, YN-05) ----------------------------


class CountingStream(io.BytesIO):
    """Yüklenen dosya gibi davranır; sunucunun kaç bayt okuduğunu sayar."""

    def __init__(self, data=JPEG):
        super().__init__(data)
        self.bytes_read = 0

    def read(self, size=-1):
        chunk = super().read(size)
        self.bytes_read += len(chunk)
        return chunk


class EndlessStream:
    """Bitmeyen dosya; sınırsız okuma testi asar diye hata verir."""

    def __init__(self):
        self.bytes_read = 0

    def read(self, size=-1):
        assert size >= 0, "dosya sınırsız okundu"
        self.bytes_read += size
        return b"\0" * size


def post_streams(session, clock, actor, vehicle_id, streams, damage):
    """Kabul yolunu, çatının verdiği yükleme nesneleriyle doğrudan çağırır."""

    def upload(stream):
        return UploadFile(file=stream, filename="foto.jpg")

    angles = ("photo_front", "photo_rear", "photo_left", "photo_right")
    return api_intake.create_intake(
        vehicle_id=vehicle_id,
        session=session,
        clock=clock,
        actor=actor,
        km_in=84_260,
        complaint="Frenlerden ses geliyor.",
        handed_over_by="Elif Örnek",
        declaration_accepted=True,
        **{name: upload(s) for name, s in zip(angles, streams, strict=True)},
        photo_damage=[upload(s) for s in damage],
    )


@pytest.mark.req("NFR-04")
def test_yetkisiz_istekte_fotograflar_okunmaz(session, clock):
    vehicle = make_vehicle(session, clock)
    tech = Actor(make_staff(session, Role.TECHNICIAN).id, Role.TECHNICIAN)
    streams = [CountingStream() for _ in range(6)]
    with pytest.raises(PermissionDeniedError):
        post_streams(session, clock, tech, vehicle.id, streams[:4], streams[4:])
    assert sum(s.bytes_read for s in streams) == 0


@pytest.mark.req("BR-08")
def test_hasar_fotografi_fazlaysa_fotograflar_okunmaz(session, clock):
    vehicle = make_vehicle(session, clock)
    advisor = Actor(make_staff(session).id, Role.ADVISOR)
    streams = [CountingStream() for _ in range(9)]
    with pytest.raises(ValidationError) as info:
        post_streams(session, clock, advisor, vehicle.id, streams[:4], streams[4:])
    assert info.value.field == "photos.damage"
    assert sum(s.bytes_read for s in streams) == 0


@pytest.mark.req("FR-05")
def test_buyuk_dosya_siniri_1_bayt_gecince_okunmaz(session, clock):
    vehicle = make_vehicle(session, clock)
    advisor = Actor(make_staff(session).id, Role.ADVISOR)
    endless = EndlessStream()
    streams = [endless, *(CountingStream() for _ in range(3))]
    with pytest.raises(ValidationError) as info:
        post_streams(session, clock, advisor, vehicle.id, streams, [])
    assert info.value.field == "photos.front"
    assert endless.bytes_read == TEN_MB + 1
