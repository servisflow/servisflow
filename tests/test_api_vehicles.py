"""UC-02 API yolları: arama, müşteri arama, hızlı kayıt, araç kartı.

ADR-007 (hata gövdesi), ADR-009 (rol), ADR-016 (oturum ve CSRF); FR-03, FR-04,
FR-15. Veriler sentetiktir (NFR-12).
"""

import pytest
from factories import make_staff
from fastapi.testclient import TestClient

from servisflow.api.app import build_app
from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.services.access import Role
from servisflow.services.auth import hash_password

PAROLA = "dogru-parola-123"
PAROLA_OZETI = hash_password(PAROLA)  # Argon2id yavaştır; bir kez hesaplanır
VEHICLE = {
    "plate": "34 abc 123",
    "brand": "Fiat",
    "model": "Egea",
    "vin": "vf1rfb00x56123456",
    "model_year": 2019,
    "color": "Beyaz",
    "owner": {
        "full_name": "Elif Örnek",
        "phone": "0555 000 00 01",
        "kind": "person",
        "contact_consent": True,
    },
}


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


def create(client, headers, **overrides):
    return client.post("/api/vehicles", json={**VEHICLE, **overrides}, headers=headers)


@pytest.mark.req("FR-04")
def test_kayit_201_ve_kimlik_doner_kart_normalize_degerleri_gosterir(client):
    headers = login(client)
    response = create(client, headers)
    assert response.status_code == 201
    card = client.get(f"/api/vehicles/{response.json()['id']}").json()
    assert card["plate"] == "34 ABC 123" and card["plate_foreign"] is False
    assert card["vin"] == "VF1RFB00X56123456"
    assert card["owner"] == {
        "id": card["owner"]["id"],
        "full_name": "Elif Örnek",
        "phone": "0555 000 00 01",
        "kind": "person",
        "contact_consent": True,
    }
    assert card["work_orders"] == [] and card["deferred_lines"] == []


@pytest.mark.req("FR-04")
def test_kayitli_musteri_kimligiyle_sahip_secilir(client):
    headers = login(client)
    first = client.get(f"/api/vehicles/{create(client, headers).json()['id']}").json()
    second = create(
        client,
        headers,
        plate="06DEF456",
        vin=None,
        owner={"customer_id": first["owner"]["id"]},
    )
    assert second.status_code == 201
    card = client.get(f"/api/vehicles/{second.json()['id']}").json()
    assert card["owner"]["id"] == first["owner"]["id"]


@pytest.mark.req("FR-04")
def test_ayni_plaka_409_alan_ve_var_olan_arac_kimligiyle_reddedilir(client):
    headers = login(client)
    first = create(client, headers).json()["id"]
    response = create(client, headers, plate="34ABC123", vin=None)
    assert response.status_code == 409
    body = response.json()
    assert (body["field"], body["existing_id"]) == ("plate", first)


@pytest.mark.req("FR-04")
@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"plate": "82 ABC 123"}, "plate"),
        ({"vin": "VF1RFB00I56123456"}, "vin"),
        ({"owner": {**VEHICLE["owner"], "phone": "4550000001"}}, "owner.phone"),
    ],
)
def test_gecersiz_alan_400_ve_alan_adiyla_doner(client, overrides, field):
    response = create(client, login(client), **overrides)
    assert response.status_code == 400
    assert response.json()["field"] == field


@pytest.mark.req("FR-04")
def test_olmayan_musteri_404(client):
    response = create(client, login(client), owner={"customer_id": 999})
    assert response.status_code == 404


@pytest.mark.req("BR-07")
def test_kimlik_numarasi_alani_istekte_yok_sayilir_ve_saklanmaz(client):
    headers = login(client)
    owner = {**VEHICLE["owner"], "tckn": "10000000146"}
    vehicle_id = create(client, headers, owner=owner).json()["id"]
    card = client.get(f"/api/vehicles/{vehicle_id}").text
    assert "10000000146" not in card


@pytest.mark.req("FR-03")
@pytest.mark.parametrize("q", ["34abc123", "34 ABC 123", "34 abc 123"])
def test_arama_esleseni_neden_ve_maskeli_telefonla_doner(client, q):
    headers = login(client)
    vehicle_id = create(client, headers).json()["id"]
    response = client.get("/api/search", params={"q": q})
    assert response.status_code == 200
    (hit,) = response.json()["hits"]
    assert hit["vehicle_id"] == vehicle_id and hit["reasons"] == ["plate"]
    assert hit["plate"] == "34 ABC 123"
    assert hit["owner_phone_masked"] == "0555 *** ** 01"


@pytest.mark.req("FR-03")
def test_sonuc_yoksa_plaka_onerisi_doner(client):
    login(client)
    body = client.get("/api/search", params={"q": "35xyz99"}).json()
    assert body == {
        "hits": [],
        "plate_candidate": "35 XYZ 99",
        "plate_candidate_foreign": False,
        "truncated": False,
    }


@pytest.mark.req("FR-03")
def test_sonuc_yoksa_yabanci_plaka_onerisi_isaretli_doner(client):
    login(client)
    body = client.get("/api/search", params={"q": "AB 123"}).json()
    assert body["plate_candidate"] == "AB123"
    assert body["plate_candidate_foreign"] is True


@pytest.mark.req("FR-04")
def test_musteri_aramasi_maskeli_telefonla_doner(client):
    headers = login(client)
    create(client, headers)
    (customer,) = client.get("/api/customers", params={"q": "elif"}).json()
    assert customer["full_name"] == "Elif Örnek"
    assert customer["phone_masked"] == "0555 *** ** 01"
    assert customer["kind"] == "person"


@pytest.mark.req("FR-15")
def test_olmayan_arac_karti_404(client):
    login(client)
    assert client.get("/api/vehicles/999").status_code == 404


@pytest.mark.req("FR-15")
@pytest.mark.parametrize("record_id", [2**63, 10**20])
def test_veritabani_araligi_disindaki_kimlik_400(client, record_id):
    headers = login(client)
    card = client.get(f"/api/vehicles/{record_id}")
    created = create(client, headers, owner={"customer_id": record_id})
    assert [card.status_code, created.status_code] == [400, 400]
    assert card.json().keys() == created.json().keys() == {"message"}


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/api/search?q=34ABC123"),
        ("GET", "/api/customers?q=elif"),
        ("GET", "/api/vehicles/1"),
        ("POST", "/api/vehicles"),
    ],
)
def test_teknisyen_403_oturumsuz_401(client, method, path):
    response = client.request(method, path, json=VEHICLE)
    assert response.status_code == 401
    headers = login(client, "usta")
    response = client.request(method, path, json=VEHICLE, headers=headers)
    assert response.status_code == 403
