"""FastAPI uygulaması: hata gövdesi, güvenlik başlıkları, ön yüz (ADR-007, ADR-017).

Her hata gövdesi `{"message": "<Türkçe mesaj>"}`'dır. Hata bir istek alanına
aitse gövdede `field`, tekil değer zaten kayıtlıysa `existing_id` da yer alır;
ikisi de istemcinin gönderdiği veriden ya da kendi erişebildiği kayıttan gelir,
iç bilgi taşımaz. Beklenmeyen
hatada kullanıcı genel mesajı görür; yığın izi yalnız sunucu günlüğüne gider
(NFR-06). Her yanıta güvenlik başlıkları eklenir; CORS ara katmanı yoktur.
İstek gövdesinin üst sınırı vardır; sınırı aşan gövde okunmadan 413 alır
(`BodyLimitMiddleware`). Yalnız fotoğraf yolunun 413 mesajı fotoğraflardan
söz eder.
"""

import logging
import secrets
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session, sessionmaker
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException

from servisflow.api import (
    appointments,
    approvals,
    auth,
    catalog,
    delivery,
    intake,
    invoices,
    jobs,
    lists,
    payments,
    reports,
    shop,
    staff,
    vehicles,
    workorders,
    workshop,
)
from servisflow.api.deps import csrf_protect
from servisflow.services import findings, photos
from servisflow.services.clock import Clock
from servisflow.services.errors import (
    AuthenticationError,
    ConflictError,
    DuplicateError,
    NotFoundError,
    PermissionDeniedError,
    ServisFlowError,
    ValidationError,
)
from servisflow.services.intake import MAX_PHOTOS as INTAKE_MAX_PHOTOS

logger = logging.getLogger(__name__)

ERROR_STATUS = {
    ValidationError: 400,
    AuthenticationError: 401,
    PermissionDeniedError: 403,
    NotFoundError: 404,
    ConflictError: 409,
}
BODY_TOO_LARGE = "Gönderilen veri çok büyük."
PHOTOS_TOO_LARGE = (
    "Gönderilen veri çok büyük. Fotoğrafların sayısını ya da boyutunu azaltın."
)
HTTP_MESSAGES = {
    401: "Giriş yapmanız gerekiyor.",
    403: "Bu işlem için yetkiniz yok.",
    404: "Aradığınız sayfa ya da kayıt bulunamadı.",
    405: "Bu adres bu işlemi desteklemiyor.",
    413: BODY_TOO_LARGE,
}
HTTP_DEFAULT = "İstek işlenemedi."
INVALID_REQUEST = "İstekteki bilgiler eksik ya da hatalı."
UNEXPECTED = "Beklenmeyen bir hata oluştu."
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data: blob:; style-src 'self';"
        " script-src 'self'; font-src 'self'; connect-src 'self';"
        " object-src 'none'; base-uri 'none'; frame-ancestors 'none';"
        " form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}
# Derlenmiş ön yüz dosyalarının adı içerikten üretilir; önbellekte kalabilirler.
ASSETS_PREFIX = "/assets/"


class ErrorOut(BaseModel):
    """Her hata yanıtının gövdesi (ADR-007).

    `field` ve `existing_id` yalnız ilgili hatada gövdeye girer.
    """

    message: str
    field: str | None = None
    existing_id: int | None = None


ERROR_RESPONSES = {
    code: {"model": ErrorOut} for code in (400, 401, 403, 404, 409, 413, 500)
}
_UNSENT_SCHEMAS = ("HTTPValidationError", "ValidationError")


def _document_errors_as_sent(app: FastAPI) -> None:
    """OpenAPI belgesinden FastAPI'nin 422 kaydını çıkarır (ADR-018).

    Uygulama doğrulama hatasında 422 değil 400 ve ErrorOut döndürür; ön yüz
    türleri belgeden üretildiği için belge döndürülmeyen yanıtı anlatmamalı.
    """
    generate = app.openapi

    def openapi() -> dict:
        if app.openapi_schema is None:
            schema = generate()
            for path in schema["paths"].values():
                for operation in path.values():
                    operation["responses"].pop("422", None)
            for name in _UNSENT_SCHEMAS:
                schema["components"]["schemas"].pop(name, None)
        return app.openapi_schema

    app.openapi = openapi


def _message(status_code: int, message: str, headers=None) -> JSONResponse:
    return JSONResponse({"message": message}, status_code=status_code, headers=headers)


def _error_body(exc: ServisFlowError) -> dict:
    body: dict = {"message": str(exc)}
    if exc.field is not None:
        body["field"] = exc.field
    if isinstance(exc, DuplicateError):
        body["existing_id"] = exc.existing_id
    return body


def _servisflow_handler(status_code: int):
    async def handle(request: Request, exc: ServisFlowError) -> JSONResponse:
        return JSONResponse(_error_body(exc), status_code=status_code)

    return handle


async def _invalid_request(request: Request, exc: Exception) -> JSONResponse:
    return _message(400, INVALID_REQUEST)


async def _http_error(request: Request, exc: HTTPException) -> JSONResponse:
    message = HTTP_MESSAGES.get(exc.status_code, HTTP_DEFAULT)
    if exc.status_code == 413 and request.scope.get("endpoint") in UPLOAD_BODY_MAX:
        message = PHOTOS_TOO_LARGE
    return _message(exc.status_code, message, exc.headers)


class GuardMiddleware:
    """Her yanıta güvenlik başlıkları; beklenmeyen hatada genel 500 yanıtı.

    Ön yüz dosyaları dışındaki yanıtlar önbelleğe alınmaz
    (`Cache-Control: no-store`): çıkıştan sonra Geri, personel sayfasını ve
    verisini tarayıcı önbelleğinden açmaz. Yolun kendi başlığı varsa kalır.

    Starlette'in en dıştaki hata katmanının yanıtı kullanıcı ara katmanından
    geçmez; 500 yanıtı başlıksız kalmasın diye hata burada yakalanır.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False
        cacheable = scope["path"].startswith(ASSETS_PREFIX)

        async def send_secured(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    headers[name] = value
                if not cacheable:
                    headers.setdefault("Cache-Control", "no-store")
            await send(message)

        try:
            await self.app(scope, receive, send_secured)
        except Exception:
            # Link anahtarı adreste geçebilir; günlüğe yolun kalıbı yazılır.
            route = getattr(scope.get("route"), "path", "?")
            logger.exception("Beklenmeyen hata: %s %s", scope["method"], route)
            if started:
                raise
            await _message(500, UNEXPECTED)(scope, receive, send_secured)


PUBLIC_PREFIX = "/api/public/"
PUBLIC_RATE_LIMIT = 120  # bir adresten dakikada müşteri isteği
PUBLIC_RATE_WINDOW = timedelta(minutes=1)
PUBLIC_RATE_TRACKED = 10_000  # bellekte tutulan en çok adres
RATE_LIMITED = "Çok fazla istek gönderildi. Bir dakika sonra yeniden deneyin."


class PublicRateLimitMiddleware:
    """Müşteri yollarında (`/api/public/`) istemci adresi başına istek sınırı
    (NFR-05, ADR-011): dakikada `PUBLIC_RATE_LIMIT` istek, fazlası 429.

    Sayaç bellekte, sabit pencerelidir; saat uygulamanın saatidir. Sınır
    geçerli ve geçersiz link için aynıdır, yanıt linkin varlığını sızdırmaz.
    Birden çok süreçte her süreç kendi sayacını tutar. Adres sayısı sınırı
    aşınca penceresi bitmiş adresler silinir.
    """

    def __init__(self, app):
        self.app = app
        self.windows: dict[str, tuple[datetime, int]] = {}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith(PUBLIC_PREFIX):
            await self.app(scope, receive, send)
            return
        address = (scope.get("client") or ("?",))[0]
        if not self._allow(address, scope["app"].state.clock.now()):
            await _message(429, RATE_LIMITED)(scope, receive, send)
            return
        await self.app(scope, receive, send)

    def _allow(self, address: str, now: datetime) -> bool:
        if len(self.windows) >= PUBLIC_RATE_TRACKED:
            self.windows = {
                key: value
                for key, value in self.windows.items()
                if now - value[0] < PUBLIC_RATE_WINDOW
            }
        start, count = self.windows.get(address, (now, 0))
        if now - start >= PUBLIC_RATE_WINDOW:
            start, count = now, 0
        self.windows[address] = (start, count + 1)
        return count < PUBLIC_RATE_LIMIT


# Fotoğraf yüklemeyen her istek: JSON gövdeleri ve kısa form alanları.
BODY_MAX = 1024 * 1024


def _upload_max(photo_count: int) -> int:
    """Fotoğraf yolu: en çok fotoğraf × fotoğraf sınırı; metin alanları ve
    multipart başlıkları için BODY_MAX kadar pay (ADR-012, YN-05)."""
    return photo_count * photos.MAX_UPLOAD_BYTES + BODY_MAX


UPLOAD_BODY_MAX = {
    intake.create_intake: _upload_max(INTAKE_MAX_PHOTOS),
    jobs.add_finding: _upload_max(findings.MAX_PHOTOS),
    jobs.apply_sync_item: _upload_max(findings.MAX_PHOTOS),
}


class BodyLimitMiddleware:
    """İstek gövdesine üst sınır: fotoğraf yolunda `UPLOAD_BODY_MAX`, diğer
    yollarda `BODY_MAX`.

    Sınır, yol bulunduktan sonra gövdenin ilk okunduğu anda belirlenir.
    `Content-Length` sınırdan büyükse gövde hiç okunmaz. Başlık yoksa ya da
    yanlışsa okunan bayt sayılır; sınır aşılınca okuma durur. İki durumda da
    yanıt 413 ve Türkçe mesajdır; fotoğraf yolunda mesaj fotoğrafları
    azaltmayı söyler (`_http_error`).
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        length = Headers(scope=scope).get("content-length", "")
        declared = int(length) if length.isdigit() else 0
        received = 0

        async def limited_receive():
            nonlocal received
            limit = UPLOAD_BODY_MAX.get(scope.get("endpoint"), BODY_MAX)
            if declared > limit:
                raise HTTPException(413)
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                raise HTTPException(413)
            return message

        await self.app(scope, limited_receive, send)


def _serve_frontend(app: FastAPI, dist: Path) -> None:
    """Derlenmiş ön yüz: /assets dosyaları, diğer GET yolları index.html."""
    index = dist / "index.html"
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    worker = dist / "sw.js"

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404)
        # Uygulama kabuğunun service worker'ı (ADR-019): kökten sunulur.
        if path == "sw.js" and worker.is_file():
            return FileResponse(worker, media_type="text/javascript")
        return FileResponse(index)


def build_app(
    session_factory: sessionmaker[Session],
    clock: Clock,
    frontend_dist: Path | None,
    link_key: bytes | None = None,
) -> FastAPI:
    """Uygulamayı kurar. `link_key` müşteri linki anahtarlarını türetir
    (ADR-011); verilmezse süreç başına rastgele bir anahtar kullanılır ve
    uygulama yeniden başlayınca linkler yenilenir. `main.create_app`
    anahtarı ortamdan ya da dosyadan okur."""
    app = FastAPI(
        title="ServisFlow",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        dependencies=[Depends(csrf_protect)],
        responses=ERROR_RESPONSES,
    )
    _document_errors_as_sent(app)
    app.state.session_factory = session_factory
    app.state.clock = clock
    app.state.link_key = link_key or secrets.token_bytes(32)
    for error_type, status_code in ERROR_STATUS.items():
        app.add_exception_handler(error_type, _servisflow_handler(status_code))
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_middleware(BodyLimitMiddleware)
    app.add_middleware(PublicRateLimitMiddleware)
    app.add_middleware(GuardMiddleware)
    app.include_router(auth.router)
    app.include_router(staff.router)
    app.include_router(shop.router)
    app.include_router(vehicles.router)
    app.include_router(intake.router)
    app.include_router(workorders.router)
    app.include_router(workshop.router)
    app.include_router(jobs.router)
    app.include_router(approvals.desk)
    app.include_router(approvals.public)
    app.include_router(payments.router)
    app.include_router(invoices.router)
    app.include_router(invoices.public)
    app.include_router(appointments.router)
    app.include_router(reports.router)
    app.include_router(catalog.packages)
    app.include_router(catalog.check_items)
    app.include_router(lists.router)
    app.include_router(lists.customers)
    app.include_router(delivery.router)
    if frontend_dist is not None and (frontend_dist / "index.html").is_file():
        _serve_frontend(app, frontend_dist)
    return app
