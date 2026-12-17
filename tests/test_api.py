"""API sözleşmesi: giriş, çerezler, CSRF, hata gövdesi, güvenlik başlıkları.

ADR-007, ADR-016, ADR-017; NFR-06, NFR-14; FR-01.
"""

import logging
from datetime import timedelta
import re
from http.cookies import SimpleCookie

import pytest
from factories import make_staff
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select

from servisflow.api.app import build_app
from servisflow.api.deps import CSRF_EXEMPT, LOCK_IN_ROUTE, UNSAFE_METHODS, DbSession
from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.repository.models import LoginAttempt, Staff
from servisflow.services import auth
from servisflow.services.access import Role
from servisflow.services.errors import (
    AuthenticationError,
    ConflictError,
    DuplicateError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.sessions import SESSION_ENDED

PAROLA = "dogru-parola-123"
TWELVE_HOURS = 12 * 60 * 60  # ADR-016
SECRET = "gizli-ic-ayrinti-/etc/servisflow"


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


@pytest.fixture
def client(app):
    return TestClient(app, base_url="https://testserver")


def login(client, username="yonetici", password=PAROLA):
    return client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )


def cookies_of(response):
    jar = {}
    for header in response.headers.get_list("set-cookie"):
        jar.update(SimpleCookie(header))
    return jar


def csrf_header(client):
    return {"X-CSRF-Token": client.cookies["sf_csrf"]}


@pytest.mark.req("FR-01")
def test_giris_personeli_ve_izinlerini_dondurur(client):
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["username"] == "yonetici" and body["role"] == "manager"
    assert body["must_change_password"] is False
    assert "manage_staff" in body["permissions"]


@pytest.mark.req("NFR-14")
def test_giris_cerezlerinin_ozellikleri(client):
    cookies = cookies_of(login(client))
    session, csrf = cookies["sf_session"], cookies["sf_csrf"]
    for morsel in (session, csrf):
        assert morsel["secure"] is True
        assert morsel["samesite"].lower() == "strict"
        assert morsel["path"] == "/"
        assert morsel["max-age"] == str(TWELVE_HOURS)
    assert session["httponly"] is True
    assert not csrf["httponly"]
    assert session.value != csrf.value


@pytest.mark.req("FR-01")
def test_me_oturumdaki_personeli_verir(client):
    login(client)
    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.json()["full_name"] == "Deneme Yönetici"


@pytest.mark.req("FR-01")
def test_oturumsuz_me_401(client):
    assert client.get("/api/auth/me").status_code == 401


@pytest.mark.req("NFR-14")
def test_cikis_oturumu_bitirir_ve_cerezleri_siler(client):
    login(client)
    old_session = client.cookies["sf_session"]
    response = client.post("/api/auth/logout", headers=csrf_header(client))
    assert response.status_code == 204
    deleted = cookies_of(response)
    assert deleted["sf_session"]["max-age"] == "0"
    assert deleted["sf_csrf"]["max-age"] == "0"
    stale = {"Cookie": f"sf_session={old_session}"}
    assert client.get("/api/auth/me", headers=stale).status_code == 401


@pytest.mark.req("NFR-14")
def test_csrf_basligi_olmadan_cikis_reddedilir_ve_oturum_surer(client):
    login(client)
    assert client.post("/api/auth/logout").status_code == 403
    assert client.get("/api/auth/me").status_code == 200


@pytest.mark.req("FR-01")
def test_baska_sekmede_cikilmissa_cikis_401(client):
    """İkinci sekmenin çerezleri yoktur; ön yüz 401'de girişe döner."""
    login(client)
    assert client.post("/api/auth/logout", headers=csrf_header(client)).status_code
    client.cookies.clear()
    response = client.post("/api/auth/logout")
    assert response.status_code == 401
    assert response.json() == {"message": SESSION_ENDED}


@pytest.mark.req("NFR-14")
def test_suresi_dolan_oturumla_cikis_401(client, clock):
    login(client)
    clock.advance(timedelta(hours=12))
    assert (
        client.post("/api/auth/logout", headers=csrf_header(client)).status_code == 401
    )


@pytest.mark.req("FR-01")
def test_hatali_girisler_kaydedilir_ve_ucuncuden_sonra_captcha_istenir(client, factory):
    for _ in range(3):
        assert login(client, password="yanlis-parola").status_code == 401
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(LoginAttempt)) == 3
        assert auth.captcha_required(session, "yonetici")
    assert login(client).status_code == 401


@pytest.mark.req("FR-02")
def test_pasif_personel_giremez(client, factory):
    with factory.begin() as session:
        staff = make_staff(
            session, Role.ADVISOR, password_hash=auth.hash_password(PAROLA)
        )
        staff.active = False
        username = staff.username
    assert login(client, username=username).status_code == 401


@pytest.mark.req("NFR-14")
def test_durumu_degistiren_her_yol_csrf_denetler(app, client):
    """Uygulamadaki her POST, PUT, PATCH ve DELETE yolu gezilir (ADR-016)."""
    routes = [
        (method, route)
        for route in iter_route_contexts(app.routes)
        for method in sorted((route.methods or set()) & UNSAFE_METHODS)
    ]
    assert CSRF_EXEMPT <= {(m, r.path) for m, r in routes}
    checked = []
    login(client)
    for method, route in routes:
        if (method, route.path) in CSRF_EXEMPT:
            continue
        path = re.sub(r"{[^}]+}", "1", route.path_format)
        response = client.request(method, path, json={})
        assert response.status_code == 403, f"{method} {route.path}"
        assert response.json().keys() == {"message"}
        checked.append(f"{method} {route.path}")
    assert "POST /api/auth/logout" in checked


@pytest.mark.req("NFR-07")
def test_durumu_degistiren_her_istek_yazma_kilidiyle_baslar(app, client, factory):
    """Her POST, PUT, PATCH ve DELETE yolunun kullandığı her bağlantı işlemi
    `BEGIN IMMEDIATE` ile açar. Kilit, isteğin ilk okumasından önce alınır;
    denetim ile yazma arasına başka bir istek giremez (NFR-07). Okuma
    istekleri kilit almaz."""
    statements = []

    def record(conn, _cursor, statement, *_):
        statements.append((id(conn.connection.dbapi_connection), statement))

    def first_statements(method, path):
        statements.clear()
        client.request(method, path, json={}, headers=headers)
        first = {}
        for connection, statement in statements:
            first.setdefault(connection, statement)
        return list(first.values())

    routes = sorted(
        (route.path == "/api/auth/logout", method, route.path_format)
        for route in iter_route_contexts(app.routes)
        for method in (route.methods or set()) & UNSAFE_METHODS
    )
    engine = factory.kw["bind"]
    login(client)
    headers = csrf_header(client)
    event.listen(engine, "before_cursor_execute", record)
    try:
        assert "BEGIN IMMEDIATE" not in first_statements("GET", "/api/auth/me")
        wrong = []
        for _, method, path_format in routes:
            if (method, path_format) in LOCK_IN_ROUTE:
                continue
            path = re.sub(r"{[^}]+}", "1", path_format)
            opened = first_statements(method, path)
            if set(opened) != {"BEGIN IMMEDIATE"}:
                wrong.append((method, path, opened))
        assert wrong == []
    finally:
        event.remove(engine, "before_cursor_execute", record)
    assert len(routes) > 10
    # Kilidi kendisi alan tek yol müşterinin kararıdır; kendi testi
    # test_api_approvals.py'dedir (imza ve link okuması kilitten önce).
    assert LOCK_IN_ROUTE == {("POST", "/api/public/links/{token}/decision")}


ERRORS = {
    "validation": ValidationError("Geçersiz."),
    "authentication": AuthenticationError("Giriş gerekli."),
    "permission": PermissionDeniedError("Yetki yok."),
    "not-found": NotFoundError("Yok."),
    "conflict": ConflictError("Çakışma."),
    "unexpected": RuntimeError(SECRET),
    "field": ValidationError("Plaka biçimi geçersiz.", field="plate"),
    "duplicate": DuplicateError("Plaka kayıtlı.", field="plate", existing_id=3),
}


@pytest.fixture
def raising_client(app):
    def raiser(kind: str):
        raise ERRORS[kind]

    app.add_api_route("/api/test/raise/{kind}", raiser, methods=["GET"])
    return TestClient(app, base_url="https://testserver")


@pytest.mark.req("NFR-06")
@pytest.mark.parametrize(
    "kind, status",
    [
        ("validation", 400),
        ("authentication", 401),
        ("permission", 403),
        ("not-found", 404),
        ("conflict", 409),
        ("unexpected", 500),
    ],
)
def test_hata_govdesi_yalniz_mesajdir(raising_client, kind, status):
    response = raising_client.get(f"/api/test/raise/{kind}")
    assert response.status_code == status
    body = response.json()
    assert body.keys() == {"message"} and isinstance(body["message"], str)
    assert SECRET not in response.text and "traceback" not in response.text.lower()
    if status != 500:
        # Ön yüz servis mesajını olduğu gibi gösterir (ADR-007).
        assert body["message"] == str(ERRORS[kind])


@pytest.mark.req("FR-04")
@pytest.mark.parametrize(
    "kind, status, extra",
    [
        ("field", 400, {"field": "plate"}),
        ("duplicate", 409, {"field": "plate", "existing_id": 3}),
    ],
)
def test_alan_hatasi_alani_tekillik_hatasi_var_olan_kaydi_da_tasir(
    raising_client, kind, status, extra
):
    """Ön yüz hatayı alanın altında, çakışmayı var olan kayda bağlantıyla gösterir."""
    response = raising_client.get(f"/api/test/raise/{kind}")
    assert response.status_code == status
    assert response.json() == {"message": str(ERRORS[kind]), **extra}


@pytest.mark.req("NFR-06")
def test_beklenmeyen_hatanin_ayrintisi_yalniz_gunlukte(raising_client, caplog):
    with caplog.at_level(logging.ERROR, logger="servisflow.api.app"):
        raising_client.get("/api/test/raise/unexpected")
    (record,) = caplog.records
    assert record.exc_info and SECRET in str(record.exc_info[1])
    assert "/api/test/raise/{kind}" in record.getMessage()


@pytest.mark.req("NFR-06")
@pytest.mark.parametrize(
    "method, path, status",
    [
        ("GET", "/api/yok", 404),
        ("POST", "/api/auth/login", 400),
        ("GET", "/api/auth/login", 405),
    ],
)
def test_cerceve_hatalari_da_ayni_govdeyi_kullanir(client, method, path, status):
    response = client.request(method, path)
    assert response.status_code == status
    assert response.json().keys() == {"message"}


@pytest.mark.req("NFR-06")
@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_belge_sayfalari_kapali(client, path):
    assert client.get(path).status_code == 404


@pytest.mark.req("NFR-14")
@pytest.mark.parametrize(
    "path", ["/api/auth/me", "/api/yok", "/api/test/raise/unexpected"]
)
def test_her_yanitta_guvenlik_basliklari(raising_client, path):
    response = raising_client.get(path)
    csp = response.headers["content-security-policy"]
    assert "default-src 'self'" in csp and "frame-ancestors 'none'" in csp
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "access-control-allow-origin" not in response.headers


@pytest.fixture
def writing_client(app):
    def write(session: DbSession, fail: bool = False):
        session.add(
            LoginAttempt(
                username="deneme", attempted_at=app.state.clock.now(), success=True
            )
        )
        session.flush()
        if fail:
            raise ConflictError("Çakışma.")

    def write_invalid(session: DbSession):
        # Kısıtı bozan kayıt; hata ancak commit sırasında ortaya çıkar.
        session.add(make_staff_row(role="owner"))

    app.add_api_route("/api/test/write", write, methods=["GET"])
    app.add_api_route("/api/test/write-invalid", write_invalid, methods=["GET"])
    return TestClient(app, base_url="https://testserver")


def make_staff_row(**overrides):
    fields = {"full_name": "Deneme", "username": "deneme", "password_hash": "x"}
    return Staff(**fields, **overrides)


def _attempts(factory):
    with factory() as session:
        return session.scalar(select(func.count()).select_from(LoginAttempt))


@pytest.mark.req("NFR-07")
def test_istek_basarida_kalici_hatada_geri_alinir(writing_client, factory):
    assert writing_client.get("/api/test/write?fail=true").status_code == 409
    assert _attempts(factory) == 0
    assert writing_client.get("/api/test/write").status_code == 200
    assert _attempts(factory) == 1


@pytest.mark.req("NFR-07")
def test_commit_hatasi_basari_olarak_donmez(writing_client):
    """Commit yanıttan önce yapılır; kayıt tutmadıysa istemci 200 görmez."""
    response = writing_client.get("/api/test/write-invalid")
    assert response.status_code == 500
    assert response.json().keys() == {"message"}


@pytest.fixture
def spa_client(factory, clock, tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>SF</title>", "utf-8")
    (dist / "assets" / "app.js").write_text("console.log(1)", "utf-8")
    (dist / "sw.js").write_text("self.addEventListener('fetch', () => {})", "utf-8")
    return TestClient(build_app(factory, clock, dist), base_url="https://testserver")


@pytest.mark.req("NFR-13")
@pytest.mark.parametrize("path", ["/", "/giris", "/l/anahtar"])
def test_on_yuz_yollari_index_html_doner(spa_client, path):
    response = spa_client.get(path)
    assert response.status_code == 200 and "<title>SF</title>" in response.text


@pytest.mark.req("NFR-13")
def test_on_yuz_dosyalari_ve_api_404(spa_client):
    assert spa_client.get("/assets/app.js").text == "console.log(1)"
    response = spa_client.get("/api/yok")
    assert response.status_code == 404 and response.json().keys() == {"message"}
    assert spa_client.get("/api").status_code == 404


@pytest.mark.req("BR-23")
def test_service_worker_kokten_javascript_olarak_sunulur(spa_client):
    response = spa_client.get("/sw.js")
    assert response.headers["content-type"].startswith("text/javascript")
    assert "addEventListener" in response.text
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.req("NFR-14")
@pytest.mark.parametrize("path", ["/", "/ayarlar", "/api/auth/me", "/api/yok"])
def test_sayfa_ve_api_yanitlari_onbellege_alinmaz(spa_client, path):
    """Çıkıştan sonra Geri, personel sayfasını tarayıcı önbelleğinden açmasın."""
    assert spa_client.get(path).headers["cache-control"] == "no-store"


@pytest.mark.req("NFR-14")
def test_oturumdaki_api_yaniti_da_onbellege_alinmaz(client):
    login(client)
    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.req("NFR-13")
def test_on_yuz_dosyalari_onbellege_alinabilir(spa_client):
    """Derlenmiş dosyaların adı içerikten üretilir; önbellek onları tutabilir."""
    assert "cache-control" not in spa_client.get("/assets/app.js").headers


@pytest.mark.req("NFR-13")
def test_derleme_yoksa_on_yuz_sunulmaz(factory, clock, tmp_path):
    client = TestClient(
        build_app(factory, clock, tmp_path), base_url="https://testserver"
    )
    assert client.get("/").status_code == 404


def _error_schema(schema, response):
    ref = response["content"]["application/json"]["schema"]["$ref"]
    return schema["components"]["schemas"][ref.rsplit("/", 1)[-1]]


@pytest.mark.req("NFR-06")
def test_openapi_belgesi_hata_govdesini_uygulamanin_dondurdugu_gibi_yazar(app):
    """Ön yüz türleri bu belgeden üretilir (ADR-018); belge 422 ya da
    `detail` gövdesi vaat ederse türler uygulamanın döndürmediği yanıtı anlatır."""
    schema = app.openapi()
    operations = [op for path in schema["paths"].values() for op in path.values()]
    assert operations
    for operation in operations:
        errors = {
            code: response
            for code, response in operation["responses"].items()
            if not code.startswith("2")
        }
        assert "422" not in errors, operation["operationId"]
        assert {"400", "401", "403", "500"} <= errors.keys(), operation["operationId"]
        for response in errors.values():
            body = _error_schema(schema, response)
            assert body["properties"].keys() == {"message", "field", "existing_id"}
            assert body["required"] == ["message"]
