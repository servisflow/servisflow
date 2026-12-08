"""İstek bağımlılıkları: veritabanı oturumu, saat, personel ve CSRF (ADR-016).

`csrf_protect` uygulamanın her yoluna bağlıdır (`build_app`). Durumu değiştiren
her istek (POST, PUT, PATCH, DELETE) çift gönderim denetiminden geçer; tek
muafiyet listesi `CSRF_EXEMPT`'tir ve CSRF testi bu listeyi okur.
"""

from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import Depends, Request
from pydantic import Field
from sqlalchemy.orm import Session

from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import Clock
from servisflow.services.sessions import resolve_actor, resolve_staff, verify_csrf

SESSION_COOKIE = "sf_session"
CSRF_COOKIE = "sf_csrf"
CSRF_HEADER = "X-CSRF-Token"
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
CSRF_EXEMPT = frozenset(
    {
        # Girişte henüz oturum ve CSRF değeri yoktur.
        ("POST", "/api/auth/login"),
        ("POST", "/api/auth/captcha"),
        # Müşteri oturum açmaz; yetkinin tek dayanağı adresteki link
        # anahtarıdır, tarayıcının kendiliğinden gönderdiği bir çerez yoktur
        # (ADR-011, ADR-016).
        ("POST", "/api/public/links/{token}/decision"),
    }
)


# Yazma kilidini kendisi alan yollar. Müşterinin karar isteği önce link
# anahtarını işlem dışında okur ve imzayı temizler; geçersiz link ve PNG çözme
# kilidi bekletmez. Kilitten sonra servis koşulu yeniden okur (ADR-011, NFR-07).
LOCK_IN_ROUTE = frozenset({("POST", "/api/public/links/{token}/decision")})


def begin_write(session: Session) -> None:
    """İşlemi `BEGIN IMMEDIATE` ile açar: yazma kilidi commit'e kadar tutulur."""
    session.connection().exec_driver_sql("BEGIN IMMEDIATE")


def db_session(request: Request) -> Iterator[Session]:
    """İstek başına tek işlem: başarıda commit; hatada kapanış işlemi geri alır.

    Durumu değiştiren istek işlemi `BEGIN IMMEDIATE` ile açar: SQLite'ın
    yazma kilidi ilk okumadan önce alınır ve commit'e kadar tutulur. Servisin
    okuyup denetlediği koşulu, yazmasından önce başka bir istek değiştiremez;
    diğer yazan istekler sırayla bekler (NFR-07). Kilit olmadan sürücü işlemi
    ilk yazmada açar ve öncesindeki okumalar işlemin dışında kalır.

    `LOCK_IN_ROUTE`'taki yol kilidi kendisi alır (`begin_write`).

    `scope="function"` ile commit yanıt gönderilmeden önce yapılır; commit
    hatası istemciye başarı olarak dönmez.
    """
    route = (request.method, getattr(request.scope.get("route"), "path", None))
    with request.app.state.session_factory() as session:
        if request.method in UNSAFE_METHODS and route not in LOCK_IN_ROUTE:
            begin_write(session)
        yield session
        session.commit()


DbSession = Annotated[Session, Depends(db_session, scope="function")]


def get_clock(request: Request) -> Clock:
    return request.app.state.clock


ClockDep = Annotated[Clock, Depends(get_clock)]


def current_staff(request: Request, session: DbSession, clock: ClockDep) -> Any:
    return resolve_staff(session, clock, request.cookies.get(SESSION_COOKIE))


def current_actor(request: Request, session: DbSession, clock: ClockDep) -> Actor:
    return resolve_actor(session, clock, request.cookies.get(SESSION_COOKIE))


CurrentStaff = Annotated[Any, Depends(current_staff)]
CurrentActor = Annotated[Actor, Depends(current_actor)]


def require_desk(actor: CurrentActor) -> None:
    """Masa yolları (iş emri, kalem, pano) yalnız yönetici ve danışmanındır.

    Yetki servis çağrısından önce denetlenir. Servis daha geniş bir yetkiyle
    yazıp yanıt sonra reddedilseydi teknisyen 403 yerine 404 ya da 409
    alırdı; yanıt kaydın var olup olmadığını sızdırırdı (NFR-04).
    """
    require(actor, Action.MANAGE_WORK_ORDER)


# Yol ve gövdedeki kayıt kimliği. SQLite INTEGER 64 bittir; daha büyük sayı
# sürücüde OverflowError (500) verirdi. Aralık dışı kimlik 400 alır.
RecordId = Annotated[int, Field(ge=1, le=2**63 - 1)]


def csrf_protect(request: Request, session: DbSession) -> None:
    route = getattr(request.scope.get("route"), "path", None)
    if request.method not in UNSAFE_METHODS or (request.method, route) in CSRF_EXEMPT:
        return
    verify_csrf(
        session,
        request.cookies.get(SESSION_COOKIE),
        request.headers.get(CSRF_HEADER),
    )
