"""FastAPI uygulaması: hata gövdesi, güvenlik başlıkları, ön yüz (ADR-007, ADR-017).

Her hata gövdesi `{"message": "<Türkçe mesaj>"}`'dır. Hata bir istek alanına
aitse gövdede `field`, tekil değer zaten kayıtlıysa `existing_id` da yer alır;
ikisi de istemcinin gönderdiği veriden ya da kendi erişebildiği kayıttan gelir,
iç bilgi taşımaz. Beklenmeyen
hatada kullanıcı genel mesajı görür; yığın izi yalnız sunucu günlüğüne gider
(NFR-06). Her yanıta güvenlik başlıkları eklenir; CORS ara katmanı yoktur.
"""

import logging
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session, sessionmaker
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException

from servisflow.api import auth, intake, jobs, shop, staff, vehicles, workorders
from servisflow.api.deps import csrf_protect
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

logger = logging.getLogger(__name__)

ERROR_STATUS = {
    ValidationError: 400,
    AuthenticationError: 401,
    PermissionDeniedError: 403,
    NotFoundError: 404,
    ConflictError: 409,
}
HTTP_MESSAGES = {
    401: "Giriş yapmanız gerekiyor.",
    403: "Bu işlem için yetkiniz yok.",
    404: "Aradığınız sayfa ya da kayıt bulunamadı.",
    405: "Bu adres bu işlemi desteklemiyor.",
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


class ErrorOut(BaseModel):
    """Her hata yanıtının gövdesi (ADR-007).

    `field` ve `existing_id` yalnız ilgili hatada gövdeye girer.
    """

    message: str
    field: str | None = None
    existing_id: int | None = None


ERROR_RESPONSES = {code: {"model": ErrorOut} for code in (400, 401, 403, 404, 409, 500)}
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
    return _message(exc.status_code, message, exc.headers)


class GuardMiddleware:
    """Her yanıta güvenlik başlıkları; beklenmeyen hatada genel 500 yanıtı.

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

        async def send_secured(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    headers[name] = value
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


def _serve_frontend(app: FastAPI, dist: Path) -> None:
    """Derlenmiş ön yüz: /assets dosyaları, diğer GET yolları index.html."""
    index = dist / "index.html"
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(index)


def build_app(
    session_factory: sessionmaker[Session],
    clock: Clock,
    frontend_dist: Path | None,
) -> FastAPI:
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
    for error_type, status_code in ERROR_STATUS.items():
        app.add_exception_handler(error_type, _servisflow_handler(status_code))
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_middleware(GuardMiddleware)
    app.include_router(auth.router)
    app.include_router(staff.router)
    app.include_router(shop.router)
    app.include_router(vehicles.router)
    app.include_router(intake.router)
    app.include_router(workorders.router)
    app.include_router(jobs.router)
    if frontend_dist is not None and (frontend_dist / "index.html").is_file():
        _serve_frontend(app, frontend_dist)
    return app
