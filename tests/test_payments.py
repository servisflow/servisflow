"""Tahsilat ve ters kayıt (UC-09; FR-17; BR-17, BR-18; KT-4).

KT-4'ün dört sütunu, bakiyenin sınırları, ters kayıt kuralları ve kaydın
değişmezliği. Kişiler ve tutarlar sentetiktir.
"""

from datetime import date
from decimal import Decimal

import pytest
from factories import make_line, make_staff, make_work_order
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from test_api_workorders import client_for
from test_api_workorders import factory  # noqa: F401 (fixture)
from test_approvals import _status
from test_delivery import Ready

from servisflow.repository.codes import PaymentStatus, Role
from servisflow.repository.models import Payment, Staff
from servisflow.services import payments
from servisflow.services.access import Actor
from servisflow.services.errors import (
    ConflictError,
    PermissionDeniedError,
    ValidationError,
)
from servisflow.services.money import payment_kurus


@pytest.fixture
def ready(session, clock):
    return Ready(session, clock)


@pytest.fixture
def manager(ready):
    staff = make_staff(ready.session, Role.MANAGER)
    return Actor(staff.id, Role.MANAGER)


def pay(ready, amount_kurus, method="cash", due_date=None):
    return payments.record_payment(
        ready.session,
        ready.clock,
        ready.actor,
        ready.order.id,
        method,
        amount_kurus,
        due_date,
    )


def total(ready):
    return payments.balance(ready.session, ready.order.id).total_kurus


# --- KT-4: ödeme durumu --------------------------------------------------------


@pytest.mark.req("KT-4")
@pytest.mark.parametrize(
    ("approved", "paid", "status"),
    [
        (0, 0, PaymentStatus.NO_AMOUNT),
        (100, 0, PaymentStatus.UNPAID),
        (100, 40, PaymentStatus.PARTIAL),
        (100, 100, PaymentStatus.PAID),
    ],
)
def test_kt4_sutunlari(approved, paid, status):
    assert payments.payment_status(approved, paid) is status


@pytest.mark.req("KT-4")
@pytest.mark.req("FR-17")
def test_kismi_ve_tam_tahsilat_bakiyeyi_ve_durumu_gunceller(ready):
    full = total(ready)
    assert payments.balance(ready.session, ready.order.id).status is (
        PaymentStatus.UNPAID
    )
    pay(ready, 2_000_00)
    after = payments.balance(ready.session, ready.order.id)
    assert (after.paid_kurus, after.balance_kurus) == (2_000_00, full - 2_000_00)
    assert after.status is PaymentStatus.PARTIAL
    pay(ready, after.balance_kurus, method="card")
    assert payments.balance(ready.session, ready.order.id).status is (
        PaymentStatus.PAID
    )


@pytest.mark.req("BR-17")
def test_onayli_tutar_yoksa_tahsilat_alinmaz(session, clock):
    advisor = make_staff(session, Role.ADVISOR)
    order = make_work_order(session, clock, advisor)
    make_line(session, clock, order, "deferred")
    with pytest.raises(ConflictError):
        payments.record_payment(
            session, clock, Actor(advisor.id, Role.ADVISOR), order.id, "cash", 100
        )


# --- BR-17: bakiye sınırı, yöntem ve vade -------------------------------------


@pytest.mark.req("BR-17")
@pytest.mark.parametrize(("offset", "accepted"), [(-1, True), (0, True), (1, False)])
def test_tutar_bakiyeyi_asamaz(ready, offset, accepted):
    amount = total(ready) + offset
    if accepted:
        pay(ready, amount)
        return
    with pytest.raises(ValidationError) as error:
        pay(ready, amount)
    assert error.value.field == "amount_try"
    assert ready.count(Payment) == 0


@pytest.mark.req("BR-17")
def test_cek_senette_vade_zorunlu_digerinde_yazilmaz(ready):
    with pytest.raises(ValidationError) as missing:
        pay(ready, 100, method="cheque_bond")
    assert missing.value.field == "due_date"
    with pytest.raises(ValidationError) as unused:
        pay(ready, 100, method="cash", due_date=date(2027, 1, 15))
    assert unused.value.field == "due_date"
    pay(ready, 100, method="cheque_bond", due_date=date(2027, 1, 15))
    with pytest.raises(ValidationError):
        pay(ready, 100, method="crypto")


@pytest.mark.req("BR-17")
def test_iptal_edilmis_is_emrine_tahsilat_alinmaz(ready):
    _status(ready.session, ready.order, "cancelled")
    with pytest.raises(ConflictError):
        pay(ready, 100)


@pytest.mark.req("BR-17")
@pytest.mark.parametrize(
    ("value", "kurus"),
    [("2000", 200_000), ("2000.5", 200_050), ("0.01", 1)],
)
def test_tutar_tam_kurustur(value, kurus):
    assert payment_kurus(Decimal(value)) == kurus


@pytest.mark.req("BR-17")
@pytest.mark.parametrize("value", ["0", "-1", "0.005", "1E+9999999", "NaN"])
def test_gecersiz_tutar_reddedilir(value):
    with pytest.raises(ValidationError):
        payment_kurus(Decimal(value))


@pytest.mark.req("BR-17")
def test_teknisyen_tahsilat_alamaz(ready):
    with pytest.raises(PermissionDeniedError):
        payments.record_payment(
            ready.session,
            ready.clock,
            Actor(ready.tech.id, Role.TECHNICIAN),
            ready.order.id,
            "cash",
            100,
        )


# --- BR-18: ters kayıt ---------------------------------------------------------


@pytest.mark.req("BR-18")
def test_ters_kayit_bakiyeyi_geri_artirir_ikincisi_reddedilir(ready, manager):
    first = pay(ready, 1_000_00)
    full = total(ready)
    reversal = payments.reverse_payment(
        ready.session, ready.clock, manager, first.id, "Yanlış tutar girildi."
    )
    assert (reversal.amount_kurus, reversal.reverses_id) == (1_000_00, first.id)
    after = payments.balance(ready.session, ready.order.id)
    assert (after.paid_kurus, after.balance_kurus) == (0, full)
    with pytest.raises(ConflictError):
        payments.reverse_payment(ready.session, ready.clock, manager, first.id, "x")
    with pytest.raises(ConflictError):
        payments.reverse_payment(
            ready.session, ready.clock, manager, reversal.id, "Ters kaydın tersi."
        )


@pytest.mark.req("BR-18")
def test_danisman_ters_kayit_yapamaz_ve_gerekce_zorunlu(ready, manager):
    first = pay(ready, 1_000_00)
    with pytest.raises(PermissionDeniedError):
        payments.reverse_payment(
            ready.session, ready.clock, ready.actor, first.id, "Gerekçe."
        )
    with pytest.raises(ValidationError) as error:
        payments.reverse_payment(ready.session, ready.clock, manager, first.id, " ")
    assert error.value.field == "reason"


@pytest.mark.req("BR-18")
@pytest.mark.req("NFR-07")
def test_tahsilat_degistirilemez_ve_silinemez(ready):
    first = pay(ready, 1_000_00)
    for statement in (
        "UPDATE payment SET amount_kurus = 1 WHERE id = :id",
        "DELETE FROM payment WHERE id = :id",
    ):
        with pytest.raises(DatabaseError):
            with ready.session.begin_nested():
                ready.session.execute(text(statement), {"id": first.id})


@pytest.mark.req("BR-18")
def test_veritabani_tutari_farkli_ters_kaydi_reddeder(ready):
    first = pay(ready, 1_000_00)
    with pytest.raises(DatabaseError):
        with ready.session.begin_nested():
            ready.session.execute(
                text(
                    "INSERT INTO payment (work_order_id, method, amount_kurus,"
                    " reverses_id, reason, recorded_by_id, recorded_at)"
                    " VALUES (:wo, 'cash', 1, :rid, 'x', :staff, :at)"
                ),
                {
                    "wo": ready.order.id,
                    "rid": first.id,
                    "staff": ready.advisor.id,
                    "at": "2026-12-09 10:00:00",
                },
            )


# --- API ------------------------------------------------------------------------


@pytest.fixture
def order_id(factory, clock):  # noqa: F811
    with factory.begin() as session:
        advisor = session.query(Staff).filter_by(username="danisman").one()
        order = make_work_order(session, clock, advisor)
        make_line(session, clock, order, "approved")
        _status(session, order, "ready")
        return order.id


@pytest.mark.req("FR-17")
def test_api_tahsilat_ters_kayit_ve_yetki(factory, clock, order_id):  # noqa: F811
    desk = client_for(factory, clock, "danisman")
    url = f"/api/work-orders/{order_id}/payments"
    empty = desk.get(url).json()
    assert empty["balance"]["status"] == "unpaid"
    response = desk.post(url, json={"method": "cash", "amount_try": "1000.50"})
    assert response.status_code == 201, response.text
    out = response.json()
    assert out["balance"]["paid_kurus"] == 100_050
    assert out["balance"]["status"] == "partial"
    payment_id = out["payments"][0]["id"]
    over = desk.post(url, json={"method": "cash", "amount_try": "999999"})
    assert (over.status_code, over.json()["field"]) == (400, "amount_try")
    reversal_url = f"/api/payments/{payment_id}/reversal"
    assert desk.post(reversal_url, json={"reason": "Yanlış"}).status_code == 403
    owner = client_for(factory, clock, "yonetici")
    reversed_ = owner.post(reversal_url, json={"reason": "Yanlış tutar."})
    assert reversed_.status_code == 201, reversed_.text
    body = reversed_.json()
    assert body["balance"]["paid_kurus"] == 0
    assert body["payments"][0]["reversed_by_id"] == body["payments"][1]["id"]
    technician = client_for(factory, clock, "usta")
    assert technician.get(url).status_code == 403
