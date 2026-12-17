"""Ek iş onayı (UC-06; FR-11, FR-12, FR-13; BR-10, BR-11, BR-12, BR-22).

Danışman "Onay iste" der: önerilen kalemlerin hepsinin fiyatı varsa iş emri
Onay bekliyor'a geçer, iş emrinin tek linki (yoksa) üretilir ve hazır mesaj
metni döner (K2: sistem mesaj göndermez). Araç sahibi linki giriş yapmadan
açar ve her önerilen kalem için karar verir; danışman telefonla alınan kararı
da aynı kurallarla işler.

Link anahtarı saklanmaz (ADR-011 güncellemesi): anahtar, sunucunun link
anahtarıyla satırdaki tohumdan HMAC-SHA256 ile türetilir; veritabanında
tohum ve anahtarın SHA-256 özeti durur. Bilinmeyen anahtar, iptal edilmiş ya
da teslim edilmiş iş emrinin linki aynı genel yanıtı alır (NFR-05).

Karar tek işlemdedir ve idempotenttir (ADR-013, NFR-07): her kalem tek
koşullu güncellemeyle yazılır; koşul kalemin hâlâ önerildi ve iş emrinin hâlâ
Onay bekliyor olmasıdır. Koşul tutmayan bir kalem bütün kararı geri aldırır.
Aynı karar ikinci kez gelirse hiçbir şey yazılmaz ("Kararınız alındı");
başka kanaldan verilmiş farklı bir karar değişmez (biçimsel modelde D3, D4).
"""

import hashlib
import hmac
import secrets
from base64 import urlsafe_b64encode
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from urllib.parse import quote

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from servisflow.repository.codes import (
    ApprovalChannel,
    ApprovalStatus,
    FindingColor,
    LineKind,
    SignerRole,
)
from servisflow.repository.models import (
    Invoice,
    CLOSED_STATUSES,
    Approval,
    ApprovalLink,
    Customer,
    Finding,
    Intake,
    LineItem,
    Photo,
    ServiceSlip,
    ShopSettings,
    Signature,
    Staff,
    Vehicle,
    WorkOrder,
)
from servisflow.services.access import SYSTEM, Action, Actor, require
from servisflow.services.clock import Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.findings import finding_views
from servisflow.services.payments import balance as payment_balance
from servisflow.services.photos import sanitize_signature
from servisflow.services.shop import public_contact
from servisflow.services.text import clean_text
from servisflow.services.vehicles import format_plate
from servisflow.services.workflow import (
    Status,
    offer_round,
    priced_proposal,
    transition,
)
from servisflow.services.workorders import line_amounts

NAME_MAX = 100
# Onay istenebilen durumlar; Onay bekliyor'da istek aynı linki yeniden verir.
REQUEST_STATUSES = (Status.DIAGNOSIS, Status.IN_PROGRESS, Status.AWAITING_APPROVAL)
DECISIONS = (ApprovalStatus.APPROVED, ApprovalStatus.DEFERRED)
IN_PERSON = ApprovalChannel.IN_PERSON
LINK_PATH = "l/"
# Teslimden sonra link yalnız özet ve fatura için bu süre açıktır (BR-11, ADR-022).
SUMMARY_WINDOW = timedelta(days=30)
SHOP_FALLBACK = "Servisimiz"

NOT_FOUND = "İş emri bulunamadı."
LINK_INVALID = (
    "Bu bağlantı geçerli değil ya da süresi doldu. Bilgi için servisi arayın."
)
REQUEST_CLOSED = "Onay yalnız Teşhis ve İşlemde durumundaki iş emri için istenir."
NAME_INVALID = f"Adınızı yazın (1–{NAME_MAX} karakter)."
PHONE_NAME_INVALID = f"Kararı veren kişinin adını yazın (1–{NAME_MAX} karakter)."
DECLARATION_REQUIRED = "Göndermek için beyanı onaylayın."
DECISIONS_INVALID = "Kararlar bu iş emrinin kalemleriyle eşleşmiyor."
UNDECIDED = "Her kalem için Onayla ya da Şimdilik değil seçin."
DECIDED_OTHERWISE = (
    "Bu kalemler için karar daha önce verildi. Kayıtlı kararlar gösteriliyor."
)
NOT_AWAITING = "Bu iş emri şu anda onay beklemiyor."
NO_LINK = "Bu iş emri için henüz onay istenmedi; linki yok."
LINK_CLOSED = "Kapanmış iş emrinin linki kapalıdır."
STALE = "Sayfadaki kalemler değişti. Sayfayı yenileyip yeniden karar verin."


# --- Veri şekilleri -----------------------------------------------------------


class DecisionOutcome(StrEnum):
    RECORDED = "recorded"  # kararlar bu istekle yazıldı
    ALREADY_RECORDED = "already_recorded"  # aynı kararlar zaten kayıtlıydı (6a)


@dataclass(frozen=True)
class ApprovalRequest:
    """Danışmanın göndereceği hazır mesaj (FR-11, K2)."""

    url: str
    message: str
    whatsapp_url: str


@dataclass(frozen=True)
class SignedDecision:
    """Denetlenmiş ad ve temizlenmiş imza PNG'si (BR-22)."""

    name: str
    png: bytes


@dataclass(frozen=True)
class CustomerLine:
    """Müşterinin gördüğü kalem; tutar KDV dahildir, birim fiyat gösterilmez."""

    id: int
    kind: LineKind
    description: str
    quantity_x100: int
    unit: str
    total_kurus: int
    approval_status: ApprovalStatus


@dataclass(frozen=True)
class CustomerFinding:
    """Bulgu: renk, not, bulgu fotoğrafları ve bulguya bağlı kalemler."""

    id: int
    color: FindingColor
    note: str | None
    photo_ids: list[int]
    lines: list[CustomerLine]


@dataclass(frozen=True)
class CustomerView:
    """Müşteri onay sayfası (S9). Müşterinin telefonu, iç not, birim fiyat ve
    personel adı yoktur (NFR-05, FR-29)."""

    shop_name: str
    shop_phone: str | None
    shop_district: str | None
    owner_first_name: str
    plate: str
    plate_foreign: bool
    vehicle: str
    complaint: str
    accepted: list[CustomerLine]  # kabulde yüz yüze onaylanan işler (BR-09)
    findings: list[CustomerFinding]
    other_lines: list[CustomerLine]  # bulguya bağlı olmayan ek iş kalemleri
    decision_open: bool  # karar verilecek kalem var ve iş emri onay bekliyor
    approved_total_kurus: int  # iş emrinin onaylı toplamı, KDV dahil
    offer_round: int | None  # sayfanın gösterdiği onay isteği turu (D6)
    # Durum sayfası ve teslim özeti (UC-13, S10, S22)
    status: Status
    promised_at: datetime | None
    delivered_at: datetime | None
    next_service_km: int | None
    next_service_date: date | None
    paid_kurus: int
    balance_kurus: int
    payment_status: str
    invoice_ready: bool  # gönderilmiş fatura var; PDF linkten açılır (FR-30)


@dataclass(frozen=True)
class ApprovalRecord:
    """Onay kaydının personele görünen özeti (FR-13, UC-06 8)."""

    id: int
    channel: ApprovalChannel
    approver_name: str
    approved_total_kurus: int
    recorded_by_name: str | None
    signed: bool
    decided_at: datetime


# --- Link anahtarı (BR-11, ADR-011) ---------------------------------------------


def token_hash(token: str) -> str:
    """Anahtarın veritabanında saklanan SHA-256 özeti."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _derive_token(link_key: bytes, seed: str) -> str:
    """Tohumdan link anahtarı: HMAC-SHA256, 256 bit, adres güvenli base64."""
    digest = hmac.new(link_key, seed.encode("ascii"), hashlib.sha256).digest()
    return urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _issue(link: ApprovalLink, link_key: bytes) -> str:
    """Satıra yeni tohum ve özet yazar; anahtarı döner."""
    link.token_seed = secrets.token_urlsafe(32)
    token = _derive_token(link_key, link.token_seed)
    link.token_hash = token_hash(token)
    return token


def _link_token(
    session: Session, clock: Clock, work_order_id: int, link_key: bytes
) -> str:
    """İş emrinin tek linkinin anahtarı; yoksa üretilir (BR-11, UC-06 2b).

    Sunucunun link anahtarı değiştiyse eski anahtar türetilemez; satır yeni
    tohum alır ve eski link geçersizleşir. İş emrinde yine tek link vardır.
    """
    link = session.scalar(
        select(ApprovalLink).where(ApprovalLink.work_order_id == work_order_id)
    )
    if link is None:
        link = ApprovalLink(work_order_id=work_order_id, created_at=clock.now())
        token = _issue(link, link_key)
        session.add(link)
    else:
        token = _derive_token(link_key, link.token_seed)
        if not hmac.compare_digest(token_hash(token), link.token_hash):
            token = _issue(link, link_key)
    session.flush()
    return token


def _readable(work_order: WorkOrder | None, now: datetime | None) -> bool:
    """Link okunabilir mi: açık iş emri; okuma için teslimden sonra 30 gün."""
    if work_order is None or work_order.status == Status.CANCELLED:
        return False
    if work_order.status != Status.DELIVERED:
        return True
    closed = work_order.closed_at
    return now is not None and closed is not None and now - closed <= SUMMARY_WINDOW


def open_link(
    session: Session, link_key: bytes, token: str, now: datetime | None = None
) -> WorkOrder:
    """Anahtarın iş emri. Bilinmeyen anahtar ve kapanmış iş emri aynı hatayı
    alır; hangisi olduğu sızmaz (NFR-05, BR-11).

    Anahtar, sunucunun bugünkü link anahtarıyla satırdaki tohumdan
    türetilen anahtar olmalıdır: sunucu anahtarı değişince eski anahtarla
    türetilen bütün linkler hemen kapanır (ADR-011).

    `now` yalnız okuma yollarında verilir: teslim edilmiş iş emrinin linki
    teslimden sonra 30 gün özet ve fatura için açıktır. Karar yolu `now`
    vermez; teslim edilmiş iş emrinde karar kapalıdır (BR-11, UC-13 3a).

    Yalnız okur. Müşteri yolları bunu yazma kilidinden önce de çağırır:
    geçersiz link veritabanına yazmaz ve kilit istemez. Satırlar her çağrıda
    veritabanından yeniden okunur; kilitten sonraki çağrı güncel durumu görür.
    """
    link = session.scalar(
        select(ApprovalLink)
        .where(ApprovalLink.token_hash == token_hash(token))
        .execution_options(populate_existing=True)
    )
    work_order = link and session.get(
        WorkOrder, link.work_order_id, populate_existing=True
    )
    if not _readable(work_order, now):
        raise NotFoundError(LINK_INVALID)
    if not hmac.compare_digest(_derive_token(link_key, link.token_seed), token):
        raise NotFoundError(LINK_INVALID)
    return work_order


# --- Onay isteme (FR-11) ------------------------------------------------------


def _message(session: Session, work_order: WorkOrder, url: str) -> ApprovalRequest:
    """Onay bekliyor'da karar çağrısı; başka durumda kayıtların bağlantısı."""
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    phone = session.get(Customer, vehicle.customer_id).phone
    settings = session.get(ShopSettings, 1)
    shop = settings.name if settings else SHOP_FALLBACK
    plate = format_plate(vehicle.plate_normalized, vehicle.plate_foreign)
    if work_order.status == Status.AWAITING_APPROVAL:
        message = (
            f"Merhaba, {shop} olarak {plate} plakalı aracınızı inceledik."
            f" Ek iş önerilerimizi fotoğraflarıyla görüp karar vermek için: {url}"
        )
    else:
        message = (
            f"Merhaba, {shop} olarak {plate} plakalı aracınızın durumunu"
            f" buradan izleyebilirsiniz: {url}"
        )
    return ApprovalRequest(
        url=url,
        message=message,
        # Türkiye numarası 5 ile başlayan 10 hanedir (BR-06); ülke kodu 90.
        whatsapp_url=f"https://wa.me/90{phone}?text={quote(message)}",
    )


def request_approval(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    link_key: bytes,
    base_url: str,
) -> ApprovalRequest:
    """ "Onay iste" (UC-06 2): iş emri Onay bekliyor'a geçer; link ve mesaj.

    Fiyatı eksik önerilen kalem varken ya da önerilen kalem yokken istek
    reddedilir (2a); iş emri zaten Onay bekliyor'da olsa da (7a'dan sonra
    önerilen kalem kalmamış olabilir). Onay bekliyor'daki iş emrinde istek
    durumu değiştirmez ve aynı linki verir (çift tıklama, yeniden gönderim).
    """
    require(actor, Action.REQUEST_APPROVAL)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    if work_order.status not in REQUEST_STATUSES:
        raise ConflictError(REQUEST_CLOSED)
    priced_proposal(session, work_order)
    transition(session, clock, SYSTEM, work_order_id, Status.AWAITING_APPROVAL)
    token = _link_token(session, clock, work_order_id, link_key)
    return _message(session, work_order, f"{base_url.rstrip('/')}/{LINK_PATH}{token}")


def show_link(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    link_key: bytes,
    base_url: str,
) -> ApprovalRequest:
    """ "Durum linki" (FR-29, BR-11, ADR-011): açık iş emrinin tek linki ve
    hazır mesaj; link yoksa üretilir, durum değişmez. Onay bekliyor'da mesaj
    karar çağrısıdır, başka durumda durum sayfasının çağrısı. Sunucu anahtarı
    değiştiyse link yeni tohumla yenilenir. Kapanmış iş emrinde link verilmez."""
    require(actor, Action.REQUEST_APPROVAL)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    if work_order.status in CLOSED_STATUSES:
        raise ConflictError(LINK_CLOSED)
    token = _link_token(session, clock, work_order_id, link_key)
    return _message(session, work_order, f"{base_url.rstrip('/')}/{LINK_PATH}{token}")


# --- Karar (FR-12, FR-13, KT-1) -------------------------------------------------


def _lines(session: Session, work_order_id: int) -> list[LineItem]:
    return list(
        session.scalars(
            select(LineItem)
            .where(LineItem.work_order_id == work_order_id)
            .order_by(LineItem.created_at, LineItem.id)
        )
    )


def _check_decisions(decisions: Mapping[int, ApprovalStatus]) -> None:
    if not decisions or any(d not in DECISIONS for d in decisions.values()):
        raise ValidationError(DECISIONS_INVALID)


def _open_decisions(
    work_order: WorkOrder,
    lines: list[LineItem],
    decisions: Mapping[int, ApprovalStatus],
) -> bool:
    """Kararların yazılacağını (True) ya da zaten kayıtlı olduğunu (False) söyler.

    Karar, açık ve Onay bekliyor'daki iş emrinin şu anda önerilen kalemlerinin
    hepsine verilir: eksik kalem karar verilmemiş kalemdir (5a), başka kalem
    eski sayfadır (2b). Kabulde yüz yüze onaylanan kalem karar almaz (BR-09).
    Karar verilecek kalem yoksa gönderim ancak tek bir kayıtlı kararın
    tekrarıdır (`_replay`).
    """
    by_id = {line.id: line for line in lines if line.approval_channel != IN_PERSON}
    if not decisions.keys() <= by_id.keys():
        raise ValidationError(DECISIONS_INVALID)
    proposed = {
        line.id for line in lines if line.approval_status == ApprovalStatus.PROPOSED
    }
    if not (proposed and work_order.status == Status.AWAITING_APPROVAL):
        return _replay(by_id, decisions)
    shown = set(decisions)
    if shown < proposed:
        raise ValidationError(UNDECIDED)
    if shown != proposed:
        raise ConflictError(STALE)
    return True


def _replay(
    by_id: dict[int, LineItem], decisions: Mapping[int, ApprovalStatus]
) -> bool:
    """Gönderim tek bir kayıtlı kararın kalemlerini tam olarak adlandırıyorsa
    tekrardır: kararlar aynıysa hiçbir şey yazılmaz (6a, False döner),
    farklıysa başka kanalın kararı kalır (D3, D4). Hiç karar almamış kalem
    onay beklemeyen iş emrindedir; başka her gönderim eski sayfadır."""
    approval_ids = {by_id[line_id].approval_id for line_id in decisions}
    if approval_ids == {None}:
        raise ConflictError(NOT_AWAITING)
    recorded = {i for i, line in by_id.items() if line.approval_id in approval_ids}
    if len(approval_ids) != 1 or recorded != decisions.keys():
        raise ConflictError(STALE)
    if any(by_id[i].approval_status != d for i, d in decisions.items()):
        raise ConflictError(DECIDED_OTHERWISE)
    return False


def _approved_total(
    lines: list[LineItem], decisions: Mapping[int, ApprovalStatus]
) -> int:
    """Karardan sonraki onaylı toplam, KDV dahil (BR-03, BR-10). Onaylı
    kalemin fiyatı her zaman vardır; toplam 0'dan büyükse onaylı kalem vardır."""
    return sum(
        line_amounts(line).total_kurus
        for line in lines
        if decisions.get(line.id, line.approval_status) == ApprovalStatus.APPROVED
    )


def _write_decisions(
    session: Session,
    work_order_id: int,
    decisions: Mapping[int, ApprovalStatus],
    approval: Approval,
) -> None:
    """Her kalem tek koşullu güncellemeyle yazılır (ADR-013). Koşul tutmazsa
    ConflictError işlemin hepsini geri aldırır; yarım karar kalmaz."""
    awaiting = select(WorkOrder.id).where(
        WorkOrder.id == work_order_id,
        WorkOrder.status == Status.AWAITING_APPROVAL,
    )
    for line_id, decision in sorted(decisions.items()):
        result = session.execute(
            update(LineItem)
            .where(
                LineItem.id == line_id,
                LineItem.approval_status == ApprovalStatus.PROPOSED,
                LineItem.work_order_id.in_(awaiting),
            )
            .values(
                approval_status=decision,
                approval_channel=approval.channel,
                approval_id=approval.id,
            )
            # Oturumdaki kalem nesneleri de yeni kararı görsün (yanıt aynı
            # oturumda müşteri sayfasını yeniden kurar).
            .execution_options(synchronize_session="fetch")
        )
        if result.rowcount != 1:
            raise ConflictError(STALE)


def _decide(
    session: Session,
    clock: Clock,
    work_order: WorkOrder,
    decisions: Mapping[int, ApprovalStatus],
    seen_round: int,
    approval: Approval,
    signature: Signature | None = None,
) -> DecisionOutcome:
    """Kararları, imzayı ve onay kaydını aynı işlemde yazar; onaylı kalem
    varsa iş emri İşlemde'ye geçer, yoksa Onay bekliyor'da kalır (KT-1, 7a).
    Kararlar zaten kayıtlıysa hiçbir şey yazılmaz (6a). Karar verenin
    gördüğü tur (`seen_round`) eskiyse karar yazılmaz (D6)."""
    _check_decisions(decisions)
    if work_order.status in CLOSED_STATUSES:  # BR-11, BR-14
        raise ConflictError(NOT_AWAITING)
    lines = _lines(session, work_order.id)
    if not _open_decisions(work_order, lines, decisions):
        return DecisionOutcome.ALREADY_RECORDED
    if seen_round != offer_round(session, work_order.id):
        raise ConflictError(STALE)
    approval.work_order_id = work_order.id
    approval.approved_total_kurus = _approved_total(lines, decisions)
    approval.decided_at = clock.now()
    if signature is not None:
        session.add(signature)
        session.flush()
        approval.signature_id = signature.id
    session.add(approval)
    session.flush()
    _write_decisions(session, work_order.id, decisions, approval)
    if approval.approved_total_kurus > 0:
        transition(session, clock, SYSTEM, work_order.id, Status.IN_PROGRESS)
    return DecisionOutcome.RECORDED


def sign(
    approver_name: str, declaration_accepted: bool, signature: bytes
) -> SignedDecision:
    """Ad, beyan ve imza denetlenir; imza meta verisiz PNG'ye çevrilir
    (UC-06 6, 6b; BR-22). Veritabanına dokunmaz: API bunu yazma kilidinden
    önce çağırır, PNG çözme kilidi bekletmez (NFR-07)."""
    name = clean_text(approver_name, 1, NAME_MAX, NAME_INVALID, collapse=True)
    if declaration_accepted is not True:
        raise ValidationError(DECLARATION_REQUIRED, field="declaration_accepted")
    return SignedDecision(name=name, png=sanitize_signature(signature))


def submit_customer_decision(
    session: Session,
    clock: Clock,
    link_key: bytes,
    token: str,
    decisions: Mapping[int, ApprovalStatus],
    seen_round: int,
    signed: SignedDecision,
) -> DecisionOutcome:
    """Araç sahibinin linkten kararı (UC-06 5–7, FR-12, BR-22).

    İmza ve onay kaydı kararlarla aynı işlemde yazılır. Aynı kararlar ikinci
    kez gelirse hiçbir şey yazılmaz (6a).
    """
    work_order = open_link(session, link_key, token)
    signature = Signature(
        signer_name=signed.name,
        signer_role=SignerRole.VEHICLE_OWNER,
        data=signed.png,
        size_bytes=len(signed.png),
        sha256=hashlib.sha256(signed.png).hexdigest(),
        signed_at=clock.now(),
    )
    approval = Approval(
        channel=ApprovalChannel.LINK,
        approver_name=signed.name,
        declaration_accepted=True,
    )
    return _decide(
        session, clock, work_order, decisions, seen_round, approval, signature
    )


def record_phone_decision(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    decisions: Mapping[int, ApprovalStatus],
    seen_round: int,
    approver_name: str,
) -> DecisionOutcome:
    """Danışmanın telefonla aldığı karar (UC-06 3a, FR-13): kurallar linkteki
    kararla aynıdır; kanal "telefon", imza yok, kaydeden danışman saklanır."""
    require(actor, Action.REQUEST_APPROVAL)
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    name = clean_text(approver_name, 1, NAME_MAX, PHONE_NAME_INVALID, collapse=True)
    approval = Approval(
        channel=ApprovalChannel.PHONE,
        approver_name=name,
        declaration_accepted=False,
        recorded_by_id=actor.staff_id,
    )
    return _decide(session, clock, work_order, decisions, seen_round, approval)


# --- Müşteri sayfası (FR-12) --------------------------------------------------


def _customer_line(line: LineItem) -> CustomerLine:
    amounts = line_amounts(line)
    return CustomerLine(
        id=line.id,
        kind=LineKind(line.kind),
        description=line.description,
        quantity_x100=line.quantity_x100,
        unit=line.unit,
        total_kurus=amounts.total_kurus if amounts else 0,
        approval_status=ApprovalStatus(line.approval_status),
    )


def _mark_opened(session: Session, clock: Clock, token: str) -> None:
    """Açılma zamanlarını yazar (BR-11); iptal edilmemiş iş emrinin linkinde.

    İşlemi açan deyimdir: önceki okuma işlemin dışındadır, okuma kilidi
    tutulmadan yazma kilidi istenir ve eş zamanlı açılışlar birbirini
    kilitlemez. Arada iş emri kapandıysa hiçbir satır değişmez."""
    now = clock.now()
    session.execute(
        update(ApprovalLink)
        .where(
            ApprovalLink.token_hash == token_hash(token),
            ApprovalLink.work_order_id.in_(
                select(WorkOrder.id).where(WorkOrder.status != Status.CANCELLED)
            ),
        )
        .values(
            first_opened_at=func.coalesce(ApprovalLink.first_opened_at, now),
            last_opened_at=now,
        )
        .execution_options(synchronize_session=False)
    )


def _visible_lines(session: Session, work_order: WorkOrder) -> list[LineItem]:
    """Müşterinin gördüğü kalemler. Onay istenmeden önce önerilen kalemin
    fiyatı kesin değildir; Onay bekliyor dışında önerildi kalem gösterilmez."""
    awaiting = work_order.status == Status.AWAITING_APPROVAL
    return [
        line
        for line in _lines(session, work_order.id)
        if line_amounts(line)
        and (awaiting or line.approval_status != ApprovalStatus.PROPOSED)
    ]


def _group(lines: list[LineItem]):
    """Kabulde yüz yüze onaylananlar ve bulguya göre ek iş kalemleri (BR-09)."""
    accepted: list[CustomerLine] = []
    by_finding: dict[int | None, list[CustomerLine]] = {}
    for line in lines:
        if line.approval_channel == IN_PERSON:
            accepted.append(_customer_line(line))
        else:
            by_finding.setdefault(line.finding_id, []).append(_customer_line(line))
    return accepted, by_finding


def customer_view(
    session: Session, clock: Clock, link_key: bytes, token: str
) -> CustomerView:
    """Linkin sayfası (S9): servis, araç, şikâyet, bulgular ve ek iş kalemleri.

    Kapanmış iş emri ve bilinmeyen anahtar aynı hatayı alır (4a) ve
    veritabanına yazmaz: önce okunur, açılma zamanı yalnız geçerli linkte
    yazılır, sonra iş emri kilit altında yeniden okunur.
    """
    now = clock.now()
    open_link(session, link_key, token, now)
    _mark_opened(session, clock, token)
    work_order = open_link(session, link_key, token, now)
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    slip = _latest_slip(session, vehicle.id)
    money = payment_balance(session, work_order.id)
    contact = public_contact(session)
    settings = session.get(ShopSettings, 1)
    lines = _visible_lines(session, work_order)
    accepted, by_finding = _group(lines)
    return CustomerView(
        shop_name=contact.name or SHOP_FALLBACK,
        shop_phone=contact.phone,
        shop_district=settings and settings.city_district,
        owner_first_name=session.get(Customer, vehicle.customer_id).full_name.split()[
            0
        ],
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        vehicle=f"{vehicle.brand} {vehicle.model}",
        complaint=session.get(Intake, work_order.intake_id).complaint,
        accepted=accepted,
        findings=[
            CustomerFinding(
                id=view.id,
                color=view.color,
                note=view.note,
                photo_ids=view.photo_ids,
                lines=by_finding.get(view.id, []),
            )
            for view in finding_views(session, work_order.id)
        ],
        other_lines=by_finding.get(None, []),
        decision_open=any(
            line.approval_status == ApprovalStatus.PROPOSED for line in lines
        ),
        approved_total_kurus=_approved_total(lines, {}),
        offer_round=offer_round(session, work_order.id),
        status=Status(work_order.status),
        promised_at=work_order.promised_at,
        delivered_at=work_order.closed_at,
        next_service_km=slip and slip.next_service_km,
        next_service_date=slip and slip.next_service_date,
        paid_kurus=money.paid_kurus,
        balance_kurus=money.balance_kurus,
        payment_status=money.status.value,
        invoice_ready=session.scalar(
            select(Invoice.send_status).where(Invoice.work_order_id == work_order.id)
        )
        == "sent",
    )


def _latest_slip(session: Session, vehicle_id: int) -> ServiceSlip | None:
    """Aracın son servis fişi: sonraki bakım bilgisi (BR-26, FR-29)."""
    return session.scalar(
        select(ServiceSlip)
        .join(WorkOrder, ServiceSlip.work_order_id == WorkOrder.id)
        .where(WorkOrder.vehicle_id == vehicle_id)
        .order_by(ServiceSlip.delivered_at.desc(), ServiceSlip.id.desc())
        .limit(1)
    )


def photo_bytes_for_link(
    session: Session,
    link_key: bytes,
    token: str,
    photo_id: int,
    now: datetime | None = None,
) -> bytes:
    """Müşteri linkinden bulgu fotoğrafı (ADR-011, ADR-012, NFR-12).

    Yalnız linkin iş emrindeki bulguların fotoğrafları açılır; kabul
    fotoğrafı, başka iş emrinin fotoğrafı, bilinmeyen anahtar ve kapanmış iş
    emri aynı mesajı alır (NFR-05).
    """
    work_order = open_link(session, link_key, token, now)
    owner = session.scalar(
        select(Finding.work_order_id)
        .join(Photo, Photo.finding_id == Finding.id)
        .where(Photo.id == photo_id)
    )
    if owner != work_order.id:
        raise NotFoundError(LINK_INVALID)
    return session.get(Photo, photo_id).data


# --- Personel görünümü --------------------------------------------------------


def approval_records(
    session: Session, actor: Actor, work_order_id: int
) -> list[ApprovalRecord]:
    """İş emrinin onay kayıtları, zaman sırasıyla (FR-13, UC-06 8)."""
    require(actor, Action.MANAGE_WORK_ORDER)
    rows = session.execute(
        select(Approval, Staff.full_name)
        .outerjoin(Staff, Staff.id == Approval.recorded_by_id)
        .where(Approval.work_order_id == work_order_id)
        .order_by(Approval.decided_at, Approval.id)
    )
    return [
        ApprovalRecord(
            id=approval.id,
            channel=ApprovalChannel(approval.channel),
            approver_name=approval.approver_name,
            approved_total_kurus=approval.approved_total_kurus,
            recorded_by_name=recorded_by,
            signed=approval.signature_id is not None,
            decided_at=approval.decided_at,
        )
        for approval, recorded_by in rows
    ]
