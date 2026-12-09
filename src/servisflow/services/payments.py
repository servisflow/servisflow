"""Tahsilat ve ters kayıt (UC-09, BR-17, BR-18, KT-4).

Bakiye = onaylı toplam (KDV dahil) − net tahsilat; net tahsilat = tahsilatlar −
ters kayıtlar. Tahsilat bakiyeyi aşamaz; iptal edilmiş iş emrine tahsilat
alınmaz. Kayıt silinmez ve değiştirilmez: yanlış tahsilatı servis sahibi
gerekçeyle ters kayda alır. Denetim ve yazma aynı istekte yazma kilidi altında
yapılır (ADR-010); iki eş zamanlı tahsilat bakiyeyi birlikte aşamaz.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from servisflow.repository.codes import PaymentMethod, PaymentStatus
from servisflow.repository.models import LineItem, Payment, Staff, WorkOrder
from servisflow.services import money
from servisflow.services.access import Action, Actor, require
from servisflow.services.clock import Clock
from servisflow.services.errors import ConflictError, NotFoundError, ValidationError
from servisflow.services.text import clean_text
from servisflow.services.workflow import Status
from servisflow.services.workorders import totals

NOT_FOUND = "İş emri bulunamadı."
PAYMENT_NOT_FOUND = "Tahsilat bulunamadı."
NO_AMOUNT = "İş emrinde onaylı tutar yok; tahsilat alınmaz."
CANCELLED = "İptal edilmiş iş emrine tahsilat alınmaz."
OVER_BALANCE = "Tutar kalan bakiyeyi ({balance}) aşamaz."
DUE_DATE_REQUIRED = "Çek ya da senette vade tarihi zorunludur."
DUE_DATE_UNUSED = "Vade tarihi yalnız çek ya da senette yazılır."
METHOD_INVALID = "Tahsilat yöntemi nakit, kart, havale ya da çek/senet olmalıdır."
ALREADY_REVERSED = "Bu tahsilatın ters kaydı zaten var."
REVERSAL_OF_REVERSAL = "Ters kaydın ters kaydı yapılmaz."
REASON_INVALID = "Ters kayıt için 1–200 karakter arası bir gerekçe yazın."


@dataclass(frozen=True)
class Balance:
    """Ödeme özeti: KT-4'ün girdileri ve sonucu (kuruş)."""

    total_kurus: int
    paid_kurus: int
    balance_kurus: int
    status: PaymentStatus


@dataclass(frozen=True)
class PaymentEntry:
    payment: Payment
    recorded_by_name: str
    reversed_by_id: int | None


@dataclass(frozen=True)
class PaymentsView:
    balance: Balance
    entries: list[PaymentEntry]


def payment_status(total_kurus: int, paid_kurus: int) -> PaymentStatus:
    """KT-4: onaylı toplam ve net tahsilattan ödeme durumu."""
    if total_kurus <= 0:
        return PaymentStatus.NO_AMOUNT
    if paid_kurus <= 0:
        return PaymentStatus.UNPAID
    if paid_kurus < total_kurus:
        return PaymentStatus.PARTIAL
    return PaymentStatus.PAID


def _work_order(session: Session, work_order_id: int) -> WorkOrder:
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(NOT_FOUND)
    return work_order


def _payments(session: Session, work_order_id: int) -> list[Payment]:
    return list(
        session.scalars(
            select(Payment)
            .where(Payment.work_order_id == work_order_id)
            .order_by(Payment.recorded_at, Payment.id)
        )
    )


def _balance(session: Session, work_order_id: int) -> Balance:
    lines = session.scalars(
        select(LineItem).where(LineItem.work_order_id == work_order_id)
    )
    total = totals(list(lines)).approved.total_kurus
    paid = sum(
        -p.amount_kurus if p.reverses_id else p.amount_kurus
        for p in _payments(session, work_order_id)
    )
    return Balance(total, paid, total - paid, payment_status(total, paid))


def balance(session: Session, work_order_id: int) -> Balance:
    """İş emrinin ödeme özeti (KT-4)."""
    _work_order(session, work_order_id)
    return _balance(session, work_order_id)


def payments_view(session: Session, actor: Actor, work_order_id: int) -> PaymentsView:
    require(actor, Action.MANAGE_WORK_ORDER)
    _work_order(session, work_order_id)
    rows = _payments(session, work_order_id)
    reversed_by = {p.reverses_id: p.id for p in rows if p.reverses_id}
    names = {s.id: s.full_name for s in session.scalars(select(Staff))}
    return PaymentsView(
        _balance(session, work_order_id),
        [PaymentEntry(p, names[p.recorded_by_id], reversed_by.get(p.id)) for p in rows],
    )


def _method(value: str) -> PaymentMethod:
    try:
        return PaymentMethod(value)
    except ValueError:
        raise ValidationError(METHOD_INVALID, field="method") from None


def _due_date(method: PaymentMethod, due_date: date | None) -> date | None:
    if method is PaymentMethod.CHEQUE_BOND and due_date is None:
        raise ValidationError(DUE_DATE_REQUIRED, field="due_date")
    if method is not PaymentMethod.CHEQUE_BOND and due_date is not None:
        raise ValidationError(DUE_DATE_UNUSED, field="due_date")
    return due_date


def _format_try(kurus: int) -> str:
    whole, cents = divmod(kurus, 100)
    return f"{whole:,}".replace(",", ".") + f",{cents:02d} ₺"


def record_payment(
    session: Session,
    clock: Clock,
    actor: Actor,
    work_order_id: int,
    method: str,
    amount_kurus: int,
    due_date: date | None = None,
) -> Payment:
    """Tahsilat kaydeder (BR-17). Tutar 0'dan büyük ve bakiyeyi aşmaz."""
    require(actor, Action.RECORD_PAYMENT)
    work_order = _work_order(session, work_order_id)
    if work_order.status == Status.CANCELLED:
        raise ConflictError(CANCELLED)
    kind = _method(method)
    due = _due_date(kind, due_date)
    current = _balance(session, work_order_id)
    if current.status is PaymentStatus.NO_AMOUNT:
        raise ConflictError(NO_AMOUNT)
    if amount_kurus > current.balance_kurus:
        message = OVER_BALANCE.format(balance=_format_try(current.balance_kurus))
        raise ValidationError(message, field="amount_try")
    payment = Payment(
        work_order_id=work_order_id,
        method=kind,
        amount_kurus=amount_kurus,
        due_date=due,
        recorded_by_id=actor.staff_id,
        recorded_at=clock.now(),
    )
    session.add(payment)
    session.flush()
    return payment


def reverse_payment(
    session: Session, clock: Clock, actor: Actor, payment_id: int, reason: str
) -> Payment:
    """Yanlış tahsilatı ters kayda alır (BR-18); yalnız servis sahibi."""
    require(actor, Action.REVERSE_PAYMENT)
    original = session.get(Payment, payment_id)
    if original is None:
        raise NotFoundError(PAYMENT_NOT_FOUND)
    if original.reverses_id is not None:
        raise ConflictError(REVERSAL_OF_REVERSAL)
    if session.scalar(select(Payment.id).where(Payment.reverses_id == payment_id)):
        raise ConflictError(ALREADY_REVERSED)
    try:
        text = clean_text(reason, 1, 200, REASON_INVALID)
    except ValidationError as error:
        raise ValidationError(str(error), field="reason") from None
    reversal = Payment(
        work_order_id=original.work_order_id,
        method=original.method,
        amount_kurus=original.amount_kurus,
        due_date=original.due_date,
        reverses_id=original.id,
        reason=text,
        recorded_by_id=actor.staff_id,
        recorded_at=clock.now(),
    )
    session.add(reversal)
    session.flush()
    return reversal


def to_kurus(amount: Decimal) -> int:
    """API'den gelen ondalık TL tutarını kuruşa çevirir (tam kuruş)."""
    try:
        return money.payment_kurus(amount)
    except ValidationError as error:
        raise ValidationError(str(error), field="amount_try") from None
