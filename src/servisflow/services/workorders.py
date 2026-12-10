"""İş emri, kalemler ve atölye panosu (UC-04; FR-06, FR-07, FR-08).

Danışman teknisyen atar ve söz verilen teslim zamanını girer; atama iş emrini
Açık'tan Teşhis'e ya da ("teşhis gerekmiyor") İşlemde'ye geçirir (BR-12).
Açık iş emrine eklenen kalem müşterinin kabulde istediği iştir ve onaylı
başlar (kanal: yüz yüze); sonra eklenen her kalem önerildi başlar (BR-09).
Yalnız önerildi kalem değiştirilir ya da silinir (BR-10, BR-16). Tutarlar
kalem bazında hesaplanır (BR-03); iş emri toplamı saklanmaz, onaylı
kalemlerden her okumada hesaplanır. Durum yalnız `workflow.transition()` ile
değişir (ADR-010).
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import delete, exists, select, update
from sqlalchemy.orm import Session, aliased

from servisflow.repository.codes import (
    VAT_RATES,
    ApprovalChannel,
    ApprovalStatus,
    LineKind,
    Role,
)
from servisflow.repository.models import (
    CLOSED_STATUSES,
    ApprovalLink,
    Customer,
    Finding,
    LineItem,
    ShopSettings,
    Staff,
    Vehicle,
    WorkOrder,
)
from servisflow.services import money
from servisflow.services.access import (
    Action,
    Actor,
    require,
    require_assigned,
)
from servisflow.services.clock import ISTANBUL, Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.findings import (
    FINDING_STATUSES,
    FindingView,
    finding_views,
)
from servisflow.services.text import clean_text
from servisflow.services.sync import TimerView, timer_view
from servisflow.services.workflow import (
    TRANSITIONS,
    Status,
    history,
    is_late,
    offer_round,
    pause_timers,
    transition,
)

# Kalem eklenen, değiştirilen ve silinen durumlar. Onay bekliyor'da müşteri
# kalemleri görür; o sırada değişen fiyat onay kaydıyla çelişirdi (BR-10).
LINE_STATUSES = (Status.OPEN, Status.DIAGNOSIS, Status.IN_PROGRESS)
# Panonun kolonları, soldan sağa (FR-08). Kapanan iş emri panoda yoktur.
BOARD_COLUMNS = (
    Status.OPEN,
    Status.DIAGNOSIS,
    Status.AWAITING_APPROVAL,
    Status.IN_PROGRESS,
    Status.AWAITING_PARTS,
    Status.READY,
)
# Bu geçişleri atama yapar (`assign`); durum değiştirme yolu sunmaz.
ASSIGN_TRANSITIONS = frozenset(
    {(Status.OPEN, Status.DIAGNOSIS), (Status.OPEN, Status.IN_PROGRESS)}
)
LABOR_UNIT = "saat"
# Servis ayarı kaydedilmemişse önerinin KDV oranı; danışman fiyatlarken değiştirir.
DEFAULT_VAT_RATE = 20
DESCRIPTION_MAX = 200
UNIT_MAX = 20

NOT_FOUND = "İş emri bulunamadı."
LINE_NOT_FOUND = "Kalem bulunamadı."
FINDING_NOT_FOUND = "Bulgu bulunamadı."
PROPOSALS_CLOSED = "Kalem yalnız Teşhis ve İşlemde durumundaki iş emrine önerilir."
TECHNICIAN_INVALID = "Aktif bir teknisyen seçin."
PROMISED_INVALID = "Söz verilen teslim zamanı şu andan sonra olmalıdır."
PROMISED_RANGE = "Söz verilen teslim zamanı geçerli bir tarih olmalıdır."
ALREADY_ASSIGNED = (
    "Bu iş emrine teknisyen zaten atandı. Değiştirmek için planı güncelleyin."
)
NOT_ASSIGNED = "Önce teknisyen atayın."
CLOSED = "Kapanmış iş emri değiştirilemez."
LINES_CLOSED = (
    "Bu durumdaki iş emrinde kalem eklenmez ve değiştirilmez"
    " (yalnız Açık, Teşhis ve İşlemde)."
)
LINE_LOCKED = "Onaylı ya da ertelenmiş kalem değiştirilemez ve silinemez."
DESCRIPTION_INVALID = f"Açıklama 1–{DESCRIPTION_MAX} karakter olmalıdır."
UNIT_INVALID = f"Birim 1–{UNIT_MAX} karakter olmalıdır (ör. adet, takım, litre)."
VAT_INVALID = "KDV oranı %0, %1, %10 ya da %20 olmalıdır."


# --- Veri şekilleri -----------------------------------------------------------


@dataclass(frozen=True)
class LineInput:
    """Formdan gelen kalem. İşçilikte `quantity` süredir (saat), `unit_price_try`
    saat ücretidir ve birim her zaman "saat"tir; `unit` yok sayılır."""

    kind: LineKind
    description: str
    quantity: Decimal
    unit_price_try: Decimal
    vat_rate: int
    unit: str | None = None


@dataclass(frozen=True)
class ProposalInput:
    """Bulguya bağlı fiyatsız kalem önerisi (FR-10). Fiyat ve KDV alanı yoktur;
    işçilikte `quantity` tahmini süredir (saat) ve `unit` yok sayılır."""

    kind: LineKind
    description: str
    quantity: Decimal | None
    unit: str | None = None


@dataclass(frozen=True)
class LineView:
    line: LineItem
    amounts: money.Amounts | None  # fiyatsız öneride yok


@dataclass(frozen=True)
class Totals:
    """Onaylı, önerilen ve ertelenen kalemlerin toplamı ayrı (BR-09).

    İş emri toplamı `approved`'dır; diğerleri yalnız bilgi içindir.
    """

    approved: money.Amounts
    proposed: money.Amounts
    deferred: money.Amounts
    unpriced: int  # fiyatı girilmemiş önerilen kalem sayısı


@dataclass(frozen=True)
class HistoryEntry:
    from_status: Status | None
    to_status: Status
    changed_at: datetime
    staff_name: str | None  # boşsa geçişi sistem yaptı
    reason: str | None


@dataclass(frozen=True)
class WorkOrderView:
    work_order: WorkOrder
    vehicle: Vehicle
    owner_name: str
    advisor_name: str
    technician_name: str | None
    late: bool
    findings: list[FindingView]
    lines: list[LineView]
    totals: Totals
    history: list[HistoryEntry]
    transitions: list[Status]  # personelin bu durumdan yapabildiği geçişler
    lines_open: bool  # kalem eklenebilir ve önerilen kalem değiştirilebilir
    settings: ShopSettings | None  # saat ücreti ve KDV varsayılanı
    offer_round: int | None  # onay isteğinin turu; telefon kararı bunu taşır (D6)
    has_approval_link: bool  # müşteri linki var; "Linki göster" (BR-11)


@dataclass(frozen=True)
class JobView:
    """Teknisyenin iş görünümü (A2; FR-09). Fiyat, tutar ve müşteri yoktur;
    API bu görünümden fiyat alanı olmayan yanıt kurar (FR-10)."""

    work_order: WorkOrder
    vehicle: Vehicle
    advisor_name: str
    late: bool
    findings: list[FindingView]
    lines: list[LineItem]
    history: list[HistoryEntry]
    transitions: list[Status]
    findings_open: bool  # bulgu eklenebilir ve bulguya kalem önerilebilir
    timer: "TimerView"


@dataclass(frozen=True)
class BoardCard:
    work_order_id: int
    number: str
    status: Status
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    technician_name: str | None
    promised_at: datetime | None
    late: bool
    technician_id: int | None = None


# --- Tutarlar (BR-03) ---------------------------------------------------------


def line_amounts(line: LineItem) -> money.Amounts | None:
    """Kalemin matrahı ve KDV'si; fiyatsız öneride None."""
    if line.unit_price_kurus is None:
        return None
    return money.line_amounts(line.quantity_x100, line.unit_price_kurus, line.vat_rate)


def totals(lines: list[LineItem]) -> Totals:
    """Kalemlerin onay durumuna göre toplamı. Sıra sonucu değiştirmez."""
    sums = {status: money.Amounts.ZERO for status in ApprovalStatus}
    unpriced = 0
    for line in lines:
        amounts = line_amounts(line)
        if amounts is None:
            unpriced += 1
            continue
        sums[line.approval_status] += amounts
    return Totals(
        approved=sums[ApprovalStatus.APPROVED],
        proposed=sums[ApprovalStatus.PROPOSED],
        deferred=sums[ApprovalStatus.DEFERRED],
        unpriced=unpriced,
    )


# --- Okuma --------------------------------------------------------------------


def _load(session: Session, work_order_id: int) -> WorkOrder:
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    return work_order


def _name(session: Session, staff_id: int | None) -> str | None:
    return None if staff_id is None else session.get(Staff, staff_id).full_name


def _lines(session: Session, work_order_id: int) -> list[LineItem]:
    return list(
        session.scalars(
            select(LineItem)
            .where(LineItem.work_order_id == work_order_id)
            .order_by(LineItem.created_at, LineItem.id)
        )
    )


def _history(session: Session, actor: Actor, work_order_id: int):
    changes = history(session, actor, work_order_id)
    return [
        HistoryEntry(
            from_status=None if c.from_status is None else Status(c.from_status),
            to_status=Status(c.to_status),
            changed_at=c.changed_at,
            staff_name=_name(session, c.staff_id),
            reason=c.reason,
        )
        for c in changes
    ]


def manual_transitions(status: Status, role: Role) -> list[Status]:
    """Personelin bu durumdan durum değiştirme yoluyla yapabildiği geçişler.

    Kaynak `TRANSITIONS`'tır; Açık'tan Teşhis ve İşlemde'yi atama yapar.
    Ön yüz yalnız düğme göstermek için kullanır; yetkiyi `transition` denetler.
    """
    return [
        target
        for (source, target), roles in TRANSITIONS.items()
        if source == status
        and role in roles
        and (source, target) not in ASSIGN_TRANSITIONS
    ]


def work_order_view(
    session: Session, clock: Clock, actor: Actor, work_order_id: int
) -> WorkOrderView:
    """İş emri detayı (S5): başlık, bulgular, kalemler ve tutarlar, geçmiş,
    geçişler.

    Fiyatlı görünümdür; yalnız yönetici ve danışman görür. Teknisyen kendi
    iş emrini fiyatsız `job_view` ile açar (FR-09, FR-10).
    """
    require(actor, Action.MANAGE_WORK_ORDER)
    work_order = _load(session, work_order_id)
    vehicle = session.get(Vehicle, work_order.vehicle_id)
    lines = _lines(session, work_order_id)
    status = Status(work_order.status)
    return WorkOrderView(
        work_order=work_order,
        vehicle=vehicle,
        owner_name=session.get(Customer, vehicle.customer_id).full_name,
        advisor_name=_name(session, work_order.advisor_id),
        technician_name=_name(session, work_order.technician_id),
        late=is_late(work_order, clock.now()),
        findings=finding_views(session, work_order_id),
        lines=[LineView(line, line_amounts(line)) for line in lines],
        totals=totals(lines),
        history=_history(session, actor, work_order_id),
        transitions=manual_transitions(status, actor.role),
        lines_open=status in LINE_STATUSES,
        settings=session.get(ShopSettings, 1),
        offer_round=offer_round(session, work_order_id),
        has_approval_link=has_approval_link(session, work_order_id),
    )


def has_approval_link(session: Session, work_order_id: int) -> bool:
    """İş emrinin müşteri linki var mı (BR-11: en çok bir link)."""
    return session.scalar(
        select(exists().where(ApprovalLink.work_order_id == work_order_id))
    )


def job_view(
    session: Session, clock: Clock, actor: Actor, work_order_id: int
) -> JobView:
    """Teknisyenin iş detayı (A2): başlık, bulgular, fiyatsız kalemler,
    geçmiş ve yapabildiği geçişler. Teknisyen yalnız kendisine atanmış iş
    emrini açar; başkasınınki kimlikle de açılmaz (FR-09, NFR-04)."""
    require(actor, Action.VIEW_WORK_ORDER)
    work_order = _load(session, work_order_id)
    require_assigned(actor, work_order.technician_id)
    status = Status(work_order.status)
    return JobView(
        work_order=work_order,
        vehicle=session.get(Vehicle, work_order.vehicle_id),
        advisor_name=_name(session, work_order.advisor_id),
        late=is_late(work_order, clock.now()),
        findings=finding_views(session, work_order_id),
        lines=_lines(session, work_order_id),
        history=_history(session, actor, work_order_id),
        transitions=manual_transitions(status, actor.role),
        findings_open=status in FINDING_STATUSES,
        timer=timer_view(session, clock, work_order_id, actor.staff_id),
    )


def technicians(session: Session, actor: Actor) -> list[Staff]:
    """Atanabilecek personel: aktif teknisyenler, ada göre sıralı."""
    require(actor, Action.MANAGE_WORK_ORDER)
    return list(
        session.scalars(
            select(Staff)
            .where(Staff.role == Role.TECHNICIAN, Staff.active.is_(True))
            .order_by(Staff.full_name, Staff.id)
        )
    )


def board(
    session: Session, clock: Clock, actor: Actor
) -> dict[Status, list[BoardCard]]:
    """Kapanmamış iş emirleri durum kolonlarında (FR-08).

    Kolon içinde söz verilen zamana göre sıralıdır; zamanı olmayan sonda.
    Söz verilen zamanı geçen kart "gecikti" olarak işaretlenir (BR-15).
    """
    require(actor, Action.VIEW_BOARD)
    columns: dict[Status, list[BoardCard]] = {status: [] for status in BOARD_COLUMNS}
    for card in _open_cards(session, clock):
        columns[card.status].append(card)
    return columns


def workshop_board(
    session: Session, clock: Clock, actor: Actor
) -> dict[Status, list[BoardCard]]:
    """Salt okunur, fiyatsız pano (FR-08, FR-24): TV modu ve teknisyen. Kartta
    tutar, ödeme ve müşteri yoktur; API yanıtı da bu alanları taşımaz."""
    require(actor, Action.VIEW_WORKSHOP)
    columns: dict[Status, list[BoardCard]] = {status: [] for status in BOARD_COLUMNS}
    for card in _open_cards(session, clock):
        columns[card.status].append(card)
    return columns


def my_jobs(session: Session, clock: Clock, actor: Actor) -> list[BoardCard]:
    """İşlerim (S7): personele atanmış, kapanmamış iş emirleri söz verilen
    zamana göre sıralı; zamanı olmayan sonda (FR-09). Başka teknisyenin iş
    emri listede yoktur."""
    require(actor, Action.VIEW_WORK_ORDER)
    return _open_cards(session, clock, WorkOrder.technician_id == actor.staff_id)


def _open_cards(session: Session, clock: Clock, *where) -> list[BoardCard]:
    """Kapanmamış iş emirlerinin kartları, söz verilen zamana göre sıralı."""
    technician = aliased(Staff)
    rows = session.execute(
        select(WorkOrder, Vehicle, technician.full_name)
        .join(Vehicle, Vehicle.id == WorkOrder.vehicle_id)
        .outerjoin(technician, technician.id == WorkOrder.technician_id)
        .where(WorkOrder.status.not_in(CLOSED_STATUSES), *where)
        .order_by(
            WorkOrder.promised_at.is_(None),
            WorkOrder.promised_at,
            WorkOrder.opened_at,
            WorkOrder.id,
        )
    )
    now = clock.now()
    return [
        BoardCard(
            work_order_id=work_order.id,
            number=work_order.number,
            status=Status(work_order.status),
            plate=vehicle.plate_normalized,
            plate_foreign=vehicle.plate_foreign,
            brand=vehicle.brand,
            model=vehicle.model,
            model_year=vehicle.model_year,
            technician_name=technician_name,
            promised_at=work_order.promised_at,
            late=is_late(work_order, now),
            technician_id=work_order.technician_id,
        )
        for work_order, vehicle, technician_name in rows
    ]


# --- Atama ve plan (FR-06) ----------------------------------------------------


def _technician(session: Session, technician_id: int) -> int:
    staff = session.get(Staff, technician_id)
    if staff is None or staff.role != Role.TECHNICIAN or not staff.active:
        raise ValidationError(TECHNICIAN_INVALID, field="technician_id")
    return staff.id


def _promised(clock: Clock, promised_at: datetime) -> datetime:
    """Saat dilimi verilmemişse İstanbul saatidir (BR-15); geçmiş zaman olmaz.

    Zaman UTC olarak saklanır. UTC'de 1–9999 yılları dışına düşen zaman
    (ör. 9999-12-31T23:59-05:00) saklanamaz; alan hatası alır.
    """
    if promised_at.tzinfo is None:
        promised_at = promised_at.replace(tzinfo=ISTANBUL)
    try:
        promised_at = promised_at.astimezone(timezone.utc)
    except OverflowError as exc:
        raise ValidationError(PROMISED_RANGE, field="promised_at") from exc
    if promised_at <= clock.now():
        raise ValidationError(PROMISED_INVALID, field="promised_at")
    return promised_at


def assign(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    technician_id: int,
    promised_at: datetime,
    needs_diagnosis: bool,
) -> WorkOrder:
    """Teknisyen atar, söz verilen zamanı yazar ve Açık iş emrini ilerletir.

    Teşhis gerekiyorsa Teşhis'e, periyodik bakımsa İşlemde'ye geçer (BR-12).
    Atama ve geçiş aynı işlemdedir. Aynı atama ikinci kez gelirse (çift
    tıklama) hiçbir şey değişmez; başka bir atama `ConflictError` alır.
    """
    require(actor, Action.MANAGE_WORK_ORDER)
    work_order = _load(session, work_order_id)
    technician_id = _technician(session, technician_id)
    promised_at = _promised(clock, promised_at)
    target = Status.DIAGNOSIS if needs_diagnosis else Status.IN_PROGRESS
    if work_order.status != Status.OPEN:
        if (work_order.technician_id, work_order.promised_at, work_order.status) == (
            technician_id,
            promised_at,
            target,
        ):
            return work_order
        raise ConflictError(ALREADY_ASSIGNED)
    _set_technician(session, clock, work_order, technician_id)
    work_order.promised_at = promised_at
    session.flush()
    return transition(session, clock, actor, work_order_id, target)


def _set_technician(
    session: Session, clock: Clock, work_order: WorkOrder, technician_id: int
) -> None:
    """Teknisyen değişince atama kimliği artar ve çalışan sayaç sunucu
    zamanıyla duraklar (BR-24, ADR-019 Ç5, Ç6)."""
    if work_order.technician_id == technician_id:
        return
    pause_timers(session, work_order.id, clock.now())
    work_order.technician_id = technician_id
    work_order.assignment_id += 1


def reschedule(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    technician_id: int,
    promised_at: datetime,
) -> WorkOrder:
    """Atanmış iş emrinin teknisyenini ya da söz verilen zamanını değiştirir.

    Durum değişmez. Açık iş emri önce `assign` ile atanır.
    """
    require(actor, Action.MANAGE_WORK_ORDER)
    work_order = _load(session, work_order_id)
    if work_order.status in CLOSED_STATUSES:
        raise ConflictError(CLOSED)
    if work_order.status == Status.OPEN:
        raise ConflictError(NOT_ASSIGNED)
    _set_technician(session, clock, work_order, _technician(session, technician_id))
    work_order.promised_at = _promised(clock, promised_at)
    session.flush()
    return work_order


# --- Durum (FR-07) ------------------------------------------------------------


def change_status(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    to_status: Status,
    reason: str | None = None,
) -> WorkOrder:
    """Personelin durum değiştirmesi: İşlemde ↔ Parça bekliyor, İptal ve
    teknisyenin geçişleri. Kim neyi yapar `TRANSITIONS`'tadır; iptalde
    gerekçe zorunludur (BR-12)."""
    require(actor, Action.CHANGE_STATUS)
    return transition(session, clock, actor, work_order_id, to_status, reason)


# --- Kalemler (FR-06, BR-09, BR-10, BR-16) ------------------------------------


def _field(field: str, parse, *args, **kwargs):
    """Hatayı isteğin alanına bağlar; ön yüz mesajı o alanın altında gösterir."""
    try:
        return parse(*args, **kwargs)
    except ValidationError as exc:
        raise ValidationError(str(exc), field=field) from exc


def _work_values(
    kind: LineKind, description: str, quantity: Decimal | None, unit: str | None
) -> dict:
    """Kalemin fiyat dışı alanları; formdaki sırayla denetlenir, ilk hatalı alan
    `field` ile döner. İşçilikte birim her zaman "saat"tir."""
    labor = kind == LineKind.LABOR
    description = _field(
        "description",
        clean_text,
        description,
        1,
        DESCRIPTION_MAX,
        DESCRIPTION_INVALID,
        collapse=True,
    )
    to_x100 = money.hours_to_x100 if labor else money.to_x100
    quantity_x100 = _field("quantity", to_x100, quantity)
    if not labor:
        unit = _field(
            "unit", clean_text, unit, 1, UNIT_MAX, UNIT_INVALID, collapse=True
        )
    return {
        "kind": LineKind(kind),
        "description": description,
        "quantity_x100": quantity_x100,
        "unit": LABOR_UNIT if labor else unit,
    }


def line_values(line: LineInput) -> dict:
    """Danışmanın kalemi: fiyat dışı alanlar, birim fiyat ve KDV oranı."""
    values = _work_values(line.kind, line.description, line.quantity, line.unit)
    values["unit_price_kurus"] = _field(
        "unit_price_try", money.to_kurus, line.unit_price_try
    )
    if line.vat_rate not in VAT_RATES:
        raise ValidationError(VAT_INVALID, field="vat_rate")
    values["vat_rate"] = line.vat_rate
    return values


def add_line(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    line: LineInput,
) -> LineItem:
    """Kalem ekler. Açık iş emrinde onaylı (yüz yüze), sonra önerildi (BR-09)."""
    require(actor, Action.MANAGE_WORK_ORDER)
    work_order = _load(session, work_order_id)
    if work_order.status not in LINE_STATUSES:
        raise ConflictError(LINES_CLOSED)
    values = line_values(line)
    approved = work_order.status == Status.OPEN
    item = LineItem(
        work_order_id=work_order_id,
        **values,
        approval_status=(
            ApprovalStatus.APPROVED if approved else ApprovalStatus.PROPOSED
        ),
        approval_channel=ApprovalChannel.IN_PERSON if approved else None,
        created_by_id=actor.staff_id,
        created_at=clock.now(),
    )
    session.add(item)
    session.flush()
    return item


NO_OPEN_ORDER = "Aracın kalem eklenebilen açık iş emri yok; önce kabul açın."
NOT_DEFERRED = "Yalnız ertelenen kalem yeni teklife eklenir."


def copy_deferred_line(
    session: Session, clock: Clock, actor: Actor, line_id: int
) -> LineItem:
    """ "Yeni teklife ekle" (FR-26): ertelenen kalem aracın açık iş emrine
    önerildi olarak kopyalanır; ertelenen kalem ertelendi kalır."""
    require(actor, Action.MANAGE_WORK_ORDER)
    source = _load_line(session, line_id)
    if source.approval_status != ApprovalStatus.DEFERRED:
        raise ConflictError(NOT_DEFERRED)
    vehicle_id = session.get(WorkOrder, source.work_order_id).vehicle_id
    target = session.scalar(
        select(WorkOrder).where(
            WorkOrder.vehicle_id == vehicle_id,
            WorkOrder.status.in_(LINE_STATUSES),
        )
    )
    if target is None:
        raise ConflictError(NO_OPEN_ORDER)
    item = LineItem(
        work_order_id=target.id,
        kind=source.kind,
        description=source.description,
        quantity_x100=source.quantity_x100,
        unit=source.unit,
        unit_price_kurus=source.unit_price_kurus,
        vat_rate=source.vat_rate,
        approval_status=ApprovalStatus.PROPOSED,
        created_by_id=actor.staff_id,
        created_at=clock.now(),
    )
    session.add(item)
    session.flush()
    return item


def propose_line(
    session: Session,
    clock: Clock,
    actor: Actor,
    finding_id: int,
    proposal: ProposalInput,
) -> LineItem:
    """Bulguya bağlı fiyatsız kalem önerir; kalem önerildi durumunda başlar.

    Fiyatı ve KDV oranını danışman sonra kalemi düzenleyerek girer (FR-10,
    BR-09). KDV oranı başlangıçta servis ayarının varsayılanıdır. Teknisyen
    yalnız atandığı iş emrindeki bulguya öneri yapar (NFR-04).
    """
    require(actor, Action.ADD_FINDING)
    finding = session.get(Finding, finding_id)
    if finding is None:
        raise NotFoundError(FINDING_NOT_FOUND)
    work_order = _load(session, finding.work_order_id)
    require_assigned(actor, work_order.technician_id)
    if work_order.status not in FINDING_STATUSES:
        raise ConflictError(PROPOSALS_CLOSED)
    values = _work_values(
        proposal.kind, proposal.description, proposal.quantity, proposal.unit
    )
    settings = session.get(ShopSettings, 1)
    item = LineItem(
        work_order_id=work_order.id,
        finding_id=finding.id,
        **values,
        unit_price_kurus=None,
        vat_rate=settings.default_vat_rate if settings else DEFAULT_VAT_RATE,
        approval_status=ApprovalStatus.PROPOSED,
        created_by_id=actor.staff_id,
        created_at=clock.now(),
    )
    session.add(item)
    session.flush()
    return item


def _changeable(line_id: int):
    """Değiştirilebilen kalem: önerildi ve iş emri kalem durumunda.

    Denetim güncellemenin koşuludur; araya giren müşteri kararı ya da onay
    isteği yazmayı durdurur (tek koşullu güncelleme, ADR-013)."""
    return (
        LineItem.id == line_id,
        LineItem.approval_status == ApprovalStatus.PROPOSED,
        LineItem.work_order_id.in_(
            select(WorkOrder.id).where(WorkOrder.status.in_(LINE_STATUSES))
        ),
    )


def _load_line(session: Session, line_id: int) -> LineItem:
    item = session.get(LineItem, line_id)
    if item is None:
        raise NotFoundError(LINE_NOT_FOUND)
    return item


def _refuse(session: Session, item: LineItem) -> None:
    """Değiştirilemeyen kalemin nedeni: kalemin kararı ya da iş emrinin durumu."""
    session.refresh(item)
    if item.approval_status != ApprovalStatus.PROPOSED:
        raise ConflictError(LINE_LOCKED)
    raise ConflictError(LINES_CLOSED)


def update_line(
    session: Session, actor: Actor, line_id: int, line: LineInput
) -> LineItem:
    """Önerildi kalemi değiştirir; onaylı ve ertelenen kalem kilitlidir (BR-10)."""
    require(actor, Action.MANAGE_WORK_ORDER)
    item = _load_line(session, line_id)
    if item.approval_status != ApprovalStatus.PROPOSED:
        raise ConflictError(LINE_LOCKED)
    values = line_values(line)
    result = session.execute(
        update(LineItem)
        .where(*_changeable(line_id))
        .values(
            kind=values["kind"],
            description=values["description"],
            quantity_x100=values["quantity_x100"],
            unit=values["unit"],
            unit_price_kurus=values["unit_price_kurus"],
            vat_rate=values["vat_rate"],
        )
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        _refuse(session, item)
    session.refresh(item)
    return item


def delete_line(session: Session, actor: Actor, line_id: int) -> int:
    """Önerildi kalemi siler (BR-16); iş emrinin kimliğini döner."""
    require(actor, Action.MANAGE_WORK_ORDER)
    item = _load_line(session, line_id)
    work_order_id = item.work_order_id
    result = session.execute(
        delete(LineItem)
        .where(*_changeable(line_id))
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        _refuse(session, item)
    session.expunge(item)
    return work_order_id
