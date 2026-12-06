"""İstek gövdesinin üst sınırı: sınırı aşan gövde okunmadan 413 alır.

Fotoğraf yüklemeyen her yolun sınırı 1 MiB'dir. Fotoğraf yollarının sınırı
en çok fotoğraf sayısı ile fotoğraf başına sınırın çarpımı ve 1 MiB paydır
(ADR-012, YN-05). Sınır `Content-Length` yoksa ya da yanlışsa da tutar:
uygulama gövdeden en çok sınır ve bir parça kadar okur. İstek, ASGI
düzeyinde parça parça verilir ve okunan bayt sayılır. Veriler sentetiktir.
"""

import asyncio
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
TOO_LARGE = "Gönderilen veri çok büyük. Fotoğrafların sayısını ya da boyutunu azaltın."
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


@pytest.mark.req("NFR-06")
@pytest.mark.xfail(strict=True, reason="gövde sınırı yok; düzeltme sonraki commit")
@pytest.mark.parametrize("framing", FRAMINGS)
def test_her_yolun_govdesi_sinirlidir(app, advisor, framing):
    """Fotoğraf yolları dışındaki her POST, PUT, PATCH ve DELETE yolu gezilir."""
    body = b"x" * (2 * BODY_MAX)
    routes = [
        (method, route.path_format)
        for route in iter_route_contexts(app.routes)
        for method in sorted((route.methods or set()) & UNSAFE_METHODS)
        if route.path not in UPLOAD_PHOTOS
    ]
    wrong = []
    for method, path_format in routes:
        path = re.sub(r"{[^}]+}", "1", path_format)
        status, text, consumed = call(
            app, advisor, method, path, body, "application/json", framing
        )
        refused = status == 413 and TOO_LARGE in text
        if consumed > BODY_MAX + CHUNK or not (refused or consumed == 0):
            wrong.append((method, path_format, status, consumed))
    assert wrong == []
    assert len(routes) > 10


@pytest.mark.req("NFR-06")
@pytest.mark.xfail(strict=True, reason="gövde sınırı yok; düzeltme sonraki commit")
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
    assert TOO_LARGE in text

    body, content_type = multipart(field, count, size)
    status, text, consumed = call(
        app, advisor, "POST", path, body, content_type, framing
    )
    assert status != 413 and consumed == len(body)
