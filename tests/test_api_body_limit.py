"""İstek gövdesinin üst sınırı: sınırı aşan gövde okunmadan 413 alır.

Fotoğraf yüklemeyen her yolun sınırı 1 MiB'dir. Fotoğraf yollarının sınırı
en çok fotoğraf sayısı ile fotoğraf başına sınırın çarpımı ve 1 MiB paydır
(ADR-012, YN-05). Sınır `Content-Length` yoksa ya da yanlışsa da tutar:
uygulama gövdeden en çok sınır ve bir parça kadar okur. Fotoğraf yolunun
mesajı fotoğrafları azaltmayı söyler; diğer yolların mesajı fotoğraftan söz
etmez. İstek, ASGI düzeyinde parça parça verilir ve okunan bayt sayılır.
Veriler sentetiktir.
"""

import asyncio
import json
import re

import pytest
from fastapi.routing import iter_route_contexts
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_api_workorders import work_order_id  # noqa: F401 (fixture)

from servisflow.api.app import build_app
from servisflow.api.deps import UNSAFE_METHODS
from servisflow.services import findings, intake, photos

MiB = 1024 * 1024
CHUNK = 64 * 1024
BODY_MAX = MiB
TOO_LARGE = "Gönderilen veri çok büyük."
PHOTOS_TOO_LARGE = (
    "Gönderilen veri çok büyük. Fotoğrafların sayısını ya da boyutunu azaltın."
)
INTAKE_PHOTOS = len(intake.REQUIRED_ANGLES) + intake.MAX_DAMAGE_PHOTOS
INTAKES = "/api/vehicles/{vehicle_id}/intakes"
FINDINGS = "/api/work-orders/{work_order_id}/findings"
UPLOAD_PHOTOS = {INTAKES: INTAKE_PHOTOS, FINDINGS: findings.MAX_PHOTOS}
# Content-Length gerçek, yok ya da gerçeğinden küçük.
FRAMINGS = ["gercek", "yok", "yalan"]


def upload_limit(path):
    return UPLOAD_PHOTOS[path] * photos.MAX_UPLOAD_BYTES + BODY_MAX


async def _call(app, method, path, body, content_type, length, cookies):
    """İsteği 64 KiB'lık parçalarla verir; (durum, gövde, okunan bayt) döner."""
    chunks = iter([body[i : i + CHUNK] for i in range(0, len(body), CHUNK)])
    consumed = 0
    sent = []

    async def receive():
        nonlocal consumed
        chunk = next(chunks, b"")
        consumed += len(chunk)
        return {"type": "http.request", "body": chunk, "more_body": bool(chunk)}

    async def send(message):
        sent.append(message)

    headers = [(b"content-type", content_type.encode()), (b"host", b"testserver")]
    if length is not None:
        headers.append((b"content-length", str(length).encode()))
    cookie = "; ".join(f"{name}={value}" for name, value in cookies.items())
    csrf = cookies["sf_csrf"].encode()
    headers += [(b"cookie", cookie.encode()), (b"x-csrf-token", csrf)]
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "https",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": headers,
        "server": ("testserver", 443),
        "client": ("127.0.0.1", 1),
    }
    await app(scope, receive, send)
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    text = b"".join(m.get("body", b"") for m in sent if m["type"].endswith("body"))
    return status, text.decode("utf-8"), consumed


def call(app, client, method, path, body, content_type, framing):
    length = {"gercek": len(body), "yok": None, "yalan": 100}[framing]
    cookies = dict(client.cookies)
    return asyncio.run(_call(app, method, path, body, content_type, length, cookies))


def multipart(field, count, size):
    boundary = "sinir"
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="color"\r\n\r\nok\r\n'
    ]
    head = (
        f"--{boundary}\r\nContent-Disposition: form-data; "
        f'name="{field}"; filename="a.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
    )
    data = "".join(parts).encode() + (head.encode() + b"\xff" * size + b"\r\n") * count
    return (
        data + f"--{boundary}--\r\n".encode(),
        f"multipart/form-data; boundary={boundary}",
    )


@pytest.fixture
def advisor(factory, clock):  # noqa: F811
    return client_for(factory, clock, "danisman")


@pytest.fixture
def app(factory, clock):  # noqa: F811
    return build_app(factory, clock, None)


def oversized_calls(app, client, framing):
    """Fotoğraf yolları dışındaki her POST, PUT, PATCH ve DELETE yoluna 2 MiB
    JSON gövde gönderir; (yöntem, yol, durum, mesaj, okunan bayt) döner."""
    body = b"x" * (2 * BODY_MAX)
    routes = [
        (method, route.path_format)
        for route in iter_route_contexts(app.routes)
        for method in sorted((route.methods or set()) & UNSAFE_METHODS)
        if route.path not in UPLOAD_PHOTOS
    ]
    calls = []
    for method, path_format in routes:
        path = re.sub(r"{[^}]+}", "1", path_format)
        status, text, consumed = call(
            app, client, method, path, body, "application/json", framing
        )
        message = json.loads(text)["message"] if status == 413 else None
        calls.append((method, path_format, status, message, consumed))
    return calls


@pytest.mark.req("NFR-06")
@pytest.mark.parametrize("framing", FRAMINGS)
def test_her_yolun_govdesi_sinirlidir(app, advisor, framing):
    calls = oversized_calls(app, advisor, framing)
    wrong = [
        (method, path, status, consumed)
        for method, path, status, _, consumed in calls
        if consumed > BODY_MAX + CHUNK or not (status == 413 or consumed == 0)
    ]
    assert wrong == []
    assert len(calls) > 10


@pytest.mark.req("NFR-06")
@pytest.mark.xfail(strict=True, reason="413 mesajı her yolda fotoğraftan söz ediyor")
def test_fotografsiz_yolun_mesaji_fotograftan_soz_etmez(app, advisor):
    calls = oversized_calls(app, advisor, "gercek")
    wrong = [
        (method, path, message)
        for method, path, status, message, _ in calls
        if status == 413 and message != TOO_LARGE
    ]
    assert wrong == []
    assert sum(status == 413 for _, _, status, _, _ in calls) > 10


@pytest.mark.req("NFR-06")
@pytest.mark.parametrize("framing", FRAMINGS)
@pytest.mark.parametrize(
    "path_format, field", [(INTAKES, "photo_damage"), (FINDINGS, "photos")]
)
def test_fotograf_yolunun_siniri_fotograf_sayisi_ve_boyutundan_gelir(
    app, advisor, work_order_id, path_format, field, framing  # noqa: F811
):
    limit = upload_limit(path_format)
    path = re.sub(r"{[^}]+}", str(work_order_id), path_format)
    count, size = UPLOAD_PHOTOS[path_format], photos.MAX_UPLOAD_BYTES

    body, content_type = multipart(field, count + 1, size)
    status, text, consumed = call(
        app, advisor, "POST", path, body, content_type, framing
    )
    assert (status, consumed <= limit + CHUNK) == (413, True)
    assert json.loads(text)["message"] == PHOTOS_TOO_LARGE

    body, content_type = multipart(field, count, size)
    status, text, consumed = call(
        app, advisor, "POST", path, body, content_type, framing
    )
    assert status != 413 and consumed == len(body)
