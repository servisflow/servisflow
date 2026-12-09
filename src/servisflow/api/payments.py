"""Tahsilat yolları (UC-09, FR-17, BR-17, BR-18, KT-4).

Masa yoludur (`require_desk`); ters kaydı servis katmanı yalnız servis sahibine
açar. Yanıt her zaman iş emrinin güncel ödeme özeti ve tahsilat listesidir.
"""

from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from servisflow.api.deps import (
    ClockDep,
    CurrentActor,
    DbSession,
    RecordId,
    require_desk,
)
from servisflow.api.workorders import TEXT_LIMIT
from servisflow.services import payments
from servisflow.services.payments import PaymentMethod, PaymentStatus

router = APIRouter(
    prefix="/api", tags=["payments"], dependencies=[Depends(require_desk)]
)


class PaymentIn(BaseModel):
    method: str = Field(max_length=20)
    amount_try: Decimal
    due_date: date | None = None


class ReversalIn(BaseModel):
    reason: str = Field(max_length=TEXT_LIMIT)


class BalanceOut(BaseModel):
    total_kurus: int
    paid_kurus: int
    balance_kurus: int
    status: PaymentStatus


class PaymentOut(BaseModel):
    id: int
    method: PaymentMethod
    amount_kurus: int
    due_date: date | None
    reverses_id: int | None
    reversed_by_id: int | None
    reason: str | None
    recorded_by_name: str
    recorded_at: datetime


class PaymentsOut(BaseModel):
    work_order_id: int
    balance: BalanceOut
    payments: list[PaymentOut]


def _out(work_order_id: int, view: payments.PaymentsView) -> PaymentsOut:
    return PaymentsOut(
        work_order_id=work_order_id,
        balance=BalanceOut(**vars(view.balance)),
        payments=[
            PaymentOut(
                id=entry.payment.id,
                method=PaymentMethod(entry.payment.method),
                amount_kurus=entry.payment.amount_kurus,
                due_date=entry.payment.due_date,
                reverses_id=entry.payment.reverses_id,
                reversed_by_id=entry.reversed_by_id,
                reason=entry.payment.reason,
                recorded_by_name=entry.recorded_by_name,
                recorded_at=entry.payment.recorded_at,
            )
            for entry in view.entries
        ],
    )


@router.get("/work-orders/{work_order_id}/payments")
def list_payments(
    work_order_id: RecordId, session: DbSession, actor: CurrentActor
) -> PaymentsOut:
    return _out(work_order_id, payments.payments_view(session, actor, work_order_id))


@router.post("/work-orders/{work_order_id}/payments", status_code=201)
def record_payment(
    work_order_id: RecordId,
    body: PaymentIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> PaymentsOut:
    payments.record_payment(
        session,
        clock,
        actor,
        work_order_id,
        body.method,
        payments.to_kurus(body.amount_try),
        body.due_date,
    )
    return _out(work_order_id, payments.payments_view(session, actor, work_order_id))


@router.post("/payments/{payment_id}/reversal", status_code=201)
def reverse_payment(
    payment_id: RecordId,
    body: ReversalIn,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
) -> PaymentsOut:
    reversal = payments.reverse_payment(session, clock, actor, payment_id, body.reason)
    work_order_id = reversal.work_order_id
    return _out(work_order_id, payments.payments_view(session, actor, work_order_id))
