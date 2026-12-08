"""UC-01 API yolları: CAPTCHA, parola değişimi, personel ve ayarlar.

FR-01, FR-02, BR-16, NFR-04, ADR-006, ADR-016.
"""

import re
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from servisflow.api.app import build_app
from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.services import auth

PAROLA = "dogru-parola-123"
GECICI = "gecici-parola-1"
YENI = "yeni-parola-456"
AYARLAR = {
    "name": "Deneme Oto Servis",
    "phone": "0212 555 00 00",
    "address": "Deneme Mah. Örnek Sok. No: 1",
    "hourly_rate_try": 1500,
    "default_vat_rate": 20,
}


@pytest.fixture
def factory(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'api.db'}")
    prepare_database(engine)
    factory = make_session_factory(engine)
    with factory.begin() as session:
        auth.create_first_manager(session, "Deneme Yönetici", "yonetici", PAROLA)
    yield factory
    engine.dispose()


@pytest.fixture
def app(factory, clock):
    return build_app(factory, clock, None)


def new_client(app):
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def client(app):
    return new_client(app)


def login(client, username="yonetici", password=PAROLA, **captcha):
    body = {"username": username, "password": password, **captcha}
    return client.post("/api/auth/login", json=body)


def csrf(client):
    return {"X-CSRF-Token": client.cookies["sf_csrf"]}


def post(client, path, body=None):
    return client.post(path, json=body, headers=csrf(client))


def answer_of(question):
    left, right = re.fullmatch(r"(\d+) \+ (\d+) kaç eder\?", question).groups()
    return str(int(left) + int(right))


def solved_captcha(client, username="yonetici"):
    captcha = client.post("/api/auth/captcha", json={"username": username}).json()
    return {
        "captcha_token": captcha["token"],
        "captcha_answer": answer_of(captcha["question"]),
    }


def login_together(app, bodies):
    """Her giriş gövdesini ayrı istemciden aynı anda gönderir; mesajları sayar."""
    start = threading.Barrier(len(bodies))

    def send(body):
        with new_client(app) as client:
            start.wait()
            response = client.post("/api/auth/login", json=body)
        return response.json().get("message", response.status_code)

    with ThreadPoolExecutor(len(bodies)) as pool:
        return Counter(pool.map(send, bodies))


@pytest.fixture
def manager(client):
    assert login(client).status_code == 200
    return client


def add_staff(manager, username="danisman", role="advisor"):
    body = {
        "full_name": "Deneme Danışman",
        "username": username,
        "role": role,
        "temp_password": GECICI,
    }
    return post(manager, "/api/staff", body)


@pytest.mark.req("FR-01")
@pytest.mark.parametrize("username", ["yonetici", "olmayan"])
def test_captcha_ucuncu_hatadan_sonra_istenir_ve_cozulunce_giris_acilir(
    client, username
):
    for attempt in range(3):
        captcha = client.post("/api/auth/captcha", json={"username": username})
        assert captcha.json() == {"required": False, "token": None, "question": None}
        assert login(client, username, f"yanlis-{attempt}").status_code == 401
    assert login(client, username).status_code == 401
    captcha = client.post("/api/auth/captcha", json={"username": username}).json()
    assert captcha["required"] is True
    reply = {
        "captcha_token": captcha["token"],
        "captcha_answer": answer_of(captcha["question"]),
    }
    expected = 200 if username == "yonetici" else 401
    assert login(client, username, **reply).status_code == expected


@pytest.mark.req("FR-01")
def test_kullanilan_captcha_ikinci_girisde_gecmez(client):
    for attempt in range(3):
        login(client, password=f"yanlis-{attempt}")
    reply = solved_captcha(client)
    assert login(client, password="yanlis-4", **reply).status_code == 401
    assert login(client, **reply).status_code == 401


@pytest.mark.req("FR-01")
def test_es_zamanli_hatali_girislerde_captchasiz_en_fazla_uc_parola_denenir(app):
    bodies = [{"username": "yonetici", "password": f"yanlis-{i}"} for i in range(8)]
    assert login_together(app, bodies) == {auth.LOGIN_FAILED: 3, auth.CAPTCHA_FAILED: 5}


@pytest.mark.req("FR-01")
def test_ayni_captcha_es_zamanli_girislerde_tek_denemeyi_gecirir(app, client):
    for attempt in range(3):
        login(client, password=f"yanlis-{attempt}")
    reply = solved_captcha(client)
    bodies = [
        {"username": "yonetici", "password": f"yanlis-{i}", **reply} for i in range(6)
    ]
    assert login_together(app, bodies) == {auth.LOGIN_FAILED: 1, auth.CAPTCHA_FAILED: 5}


@pytest.mark.req("FR-02")
def test_parola_degisince_eski_oturum_biter_ve_yeni_oturum_acilir(app, manager):
    other_tab = new_client(app)
    login(other_tab)
    response = post(
        manager,
        "/api/auth/password",
        {
            "current_password": PAROLA,
            "new_password": YENI,
        },
    )
    assert response.status_code == 200
    assert manager.get("/api/auth/me").status_code == 200
    assert other_tab.get("/api/auth/me").status_code == 401
    assert login(new_client(app), password=YENI).status_code == 200


@pytest.mark.req("FR-02")
def test_yanlis_mevcut_parola_400_ve_oturum_surer(manager):
    response = post(
        manager,
        "/api/auth/password",
        {
            "current_password": "yanlis-parola",
            "new_password": YENI,
        },
    )
    assert response.status_code == 400
    assert manager.get("/api/auth/me").status_code == 200


@pytest.mark.req("FR-02")
def test_gecici_parolali_personel_once_parolasini_degistirir(app, manager):
    assert add_staff(manager).status_code == 201
    staff = new_client(app)
    me = login(staff, "danisman", GECICI).json()
    assert me["must_change_password"] is True
    assert staff.get("/api/settings").status_code == 403
    assert staff.get("/api/auth/me").status_code == 200
    response = post(
        staff,
        "/api/auth/password",
        {
            "current_password": GECICI,
            "new_password": YENI,
        },
    )
    assert response.json()["must_change_password"] is False
    assert post(staff, "/api/auth/logout").status_code == 204


@pytest.mark.req("FR-02")
def test_personel_eklenir_listelenir_rolu_degisir(manager):
    added = add_staff(manager).json()
    assert added["role"] == "advisor" and added["must_change_password"] is True
    assert add_staff(manager).status_code == 409
    changed = manager.patch(
        f"/api/staff/{added['id']}", json={"role": "technician"}, headers=csrf(manager)
    )
    assert changed.json()["role"] == "technician"
    listed = {s["username"]: s for s in manager.get("/api/staff").json()}
    assert listed["danisman"]["role"] == "technician"
    assert listed["yonetici"]["active"] is True


@pytest.mark.req("FR-02")
def test_pasiflestirilen_personelin_oturumu_biter_ve_giremez(app, manager):
    added = add_staff(manager).json()
    staff = new_client(app)
    login(staff, "danisman", GECICI)
    response = post(manager, f"/api/staff/{added['id']}/deactivate")
    assert response.json()["active"] is False
    assert staff.get("/api/auth/me").status_code == 401
    assert login(new_client(app), "danisman", GECICI).status_code == 401


@pytest.mark.req("BR-16")
def test_son_aktif_yonetici_409(manager):
    me = manager.get("/api/auth/me").json()
    assert post(manager, f"/api/staff/{me['id']}/deactivate").status_code == 409
    response = manager.patch(
        f"/api/staff/{me['id']}", json={"role": "advisor"}, headers=csrf(manager)
    )
    assert response.status_code == 409
    assert response.json().keys() == {"message"}


@pytest.mark.req("FR-02")
def test_olmayan_personel_404(manager):
    assert post(manager, "/api/staff/9999/deactivate").status_code == 404
    assert post(manager, "/api/staff/9999/activate").status_code == 404


@pytest.mark.req("BR-16")
def test_pasif_personel_etkinlestirilir_ve_yeniden_girer(app, manager):
    added = add_staff(manager).json()
    post(manager, f"/api/staff/{added['id']}/deactivate")
    response = post(manager, f"/api/staff/{added['id']}/activate")
    assert response.json()["active"] is True
    assert login(new_client(app), "danisman", GECICI).status_code == 200


@pytest.mark.req("FR-02")
def test_teknisyen_uzmanligi_ve_son_giris_listede(app, manager, clock):
    body = {
        "full_name": "Deneme Usta",
        "username": "usta",
        "role": "technician",
        "temp_password": GECICI,
        "specialty": "Fren ve süspansiyon",
    }
    added = post(manager, "/api/staff", body).json()
    assert added["specialty"] == "Fren ve süspansiyon"
    assert added["last_login_at"] is None
    listed = {s["username"]: s for s in manager.get("/api/staff").json()}
    assert listed["yonetici"]["last_login_at"] == "2026-10-22T07:00:00Z"
    changed = manager.patch(
        f"/api/staff/{added['id']}",
        json={"role": "technician", "specialty": "Motor ve elektrik"},
        headers=csrf(manager),
    )
    assert changed.json()["specialty"] == "Motor ve elektrik"
    body = {**body, "username": "danisman2", "role": "advisor"}
    assert post(manager, "/api/staff", body).status_code == 400


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("staff_id", ["0", str(2**63), "99999999999999999999"])
def test_veritabani_araligi_disindaki_personel_kimligi_400(manager, staff_id):
    role = {"role": "advisor"}
    responses = [
        manager.patch(f"/api/staff/{staff_id}", json=role, headers=csrf(manager)),
        post(manager, f"/api/staff/{staff_id}/deactivate"),
    ]
    assert [r.status_code for r in responses] == [400, 400]
    assert all(r.json().keys() == {"message"} for r in responses)


@pytest.mark.req("FR-02")
def test_ayarlar_once_bos_sonra_kaydedilen_deger(manager):
    assert manager.get("/api/settings").json() is None
    saved = manager.put("/api/settings", json=AYARLAR, headers=csrf(manager))
    assert saved.status_code == 200
    assert manager.get("/api/settings").json() == {
        **AYARLAR,
        "phone": "2125550000",
        "city_district": None,
        "legal_name": None,
        "tax_office": None,
        "vkn_masked": None,
        "invoice_prefix": None,
        "promise_default": "none",
        "updated_by_name": "Deneme Yönetici",
        "updated_at": "2026-10-22T07:00:00Z",
        "next_work_order_number": "2026-0001",
    }


FATURA = {
    "city_district": "İstanbul / Kadıköy",
    "legal_name": "Deneme Otomotiv Ltd. Şti.",
    "tax_office": "Kadıköy",
    "vkn": "4540536920",
    "invoice_prefix": "SFA",
    "promise_default": "same_day_18",
}


@pytest.mark.req("BR-20")
def test_fatura_bilgileri_kaydedilir_vkn_yanitta_maskelidir(manager):
    body = {**AYARLAR, **FATURA}
    saved = manager.put("/api/settings", json=body, headers=csrf(manager))
    assert saved.status_code == 200
    read = manager.get("/api/settings")
    assert "4540536920" not in saved.text + read.text
    assert read.json()["vkn_masked"] == "4•••••••20"
    assert read.json()["invoice_prefix"] == "SFA"
    # Maskeli değeri bilen ekran VKN'yi göndermezse kayıtlı VKN kalır.
    body = {**body, "vkn": None, "legal_name": "Yeni Unvan"}
    manager.put("/api/settings", json=body, headers=csrf(manager))
    assert manager.get("/api/settings").json()["vkn_masked"] == "4•••••••20"


@pytest.mark.req("BR-20")
def test_gecersiz_vkn_400_mesajda_numara_yok(manager):
    body = {**AYARLAR, **FATURA, "vkn": "4540536921"}
    response = manager.put("/api/settings", json=body, headers=csrf(manager))
    assert response.status_code == 400
    assert "4540536921" not in response.text


@pytest.mark.req("FR-02")
def test_oturumdaki_personel_servis_adini_da_alir(manager):
    """Kabuğun kenar çubuğu servis adını personelin üstünde yazar."""
    assert manager.get("/api/auth/me").json()["shop_name"] is None
    manager.put("/api/settings", json=AYARLAR, headers=csrf(manager))
    assert manager.get("/api/auth/me").json()["shop_name"] == "Deneme Oto Servis"


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "field, value",
    [("hourly_rate_try", 1500.5), ("hourly_rate_try", 0), ("default_vat_rate", True)],
)
def test_gecersiz_ayar_400(manager, field, value):
    body = {**AYARLAR, field: value}
    response = manager.put("/api/settings", json=body, headers=csrf(manager))
    assert response.status_code == 400
    assert response.json().keys() == {"message"}


CONTROL_CHARS = ["\x00", "\x1b", "\n"]


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("char", CONTROL_CHARS)
@pytest.mark.parametrize("field", ["full_name", "username"])
def test_denetim_karakterli_personel_bilgisi_400(manager, field, char):
    body = {
        "full_name": "Deneme Danışman",
        "username": "danisman",
        "role": "advisor",
        "temp_password": GECICI,
    }
    body[field] = body[field][:3] + char + body[field][3:]
    response = post(manager, "/api/staff", body)
    assert response.status_code == 400
    assert response.json().keys() == {"message"}


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("char", ["\t", "\x1f", "\x85"])
@pytest.mark.parametrize("form", ["{}{}", "{1}{0}"])
@pytest.mark.parametrize("field", ["full_name", "username"])
def test_kenarda_denetim_karakterli_personel_bilgisi_400(manager, field, form, char):
    body = {
        "full_name": "Deneme Danışman",
        "username": "danisman",
        "role": "advisor",
        "temp_password": GECICI,
    }
    body[field] = form.format(char, body[field])
    response = post(manager, "/api/staff", body)
    assert response.status_code == 400
    assert response.json().keys() == {"message"}


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("char", CONTROL_CHARS)
@pytest.mark.parametrize("field", ["name", "address"])
def test_denetim_karakterli_servis_bilgisi_400(manager, field, char):
    body = {**AYARLAR, field: f"Deneme{char}Servis"}
    response = manager.put("/api/settings", json=body, headers=csrf(manager))
    assert response.status_code == 400
    assert response.json().keys() == {"message"}


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize("role", ["advisor", "technician"])
@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/api/staff"),
        ("POST", "/api/staff"),
        ("PATCH", "/api/staff/1"),
        ("POST", "/api/staff/1/deactivate"),
        ("POST", "/api/staff/1/activate"),
        ("GET", "/api/settings"),
        ("PUT", "/api/settings"),
    ],
)
def test_danisman_ve_teknisyen_personel_ve_ayar_yollarini_acamaz(
    app, manager, role, method, path
):
    add_staff(manager, role=role)
    staff = new_client(app)
    login(staff, "danisman", GECICI)
    post(
        staff, "/api/auth/password", {"current_password": GECICI, "new_password": YENI}
    )
    bodies = {
        "POST /api/staff": {
            "full_name": "Ad",
            "username": "baska",
            "role": "manager",
            "temp_password": GECICI,
        },
        "PATCH /api/staff/1": {"role": "advisor"},
        "PUT /api/settings": AYARLAR,
    }
    body = bodies.get(f"{method} {path}")
    response = staff.request(method, path, json=body, headers=csrf(staff))
    assert response.status_code == 403
