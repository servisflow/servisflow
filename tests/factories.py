"""Testler için sentetik kayıtlar (NFR-12). Adlar ve numaralar uydurmadır."""

from itertools import count

from servisflow.repository.codes import (
    ApprovalChannel,
    ApprovalStatus,
    CustomerKind,
    LineKind,
    Role,
)
from servisflow.repository.models import (
    Customer,
    Intake,
    LineItem,
    Staff,
    Vehicle,
    WorkOrder,
)

_serial = count(1)


def make_staff(session, role=Role.ADVISOR, active=True, password_hash="x"):
    n = next(_serial)
    staff = Staff(
        full_name=f"Deneme Personel {n}",
        username=f"personel{n}",
        password_hash=password_hash,
        role=role,
        active=active,
    )
    session.add(staff)
    session.flush()
    return staff


def make_vehicle(session, clock):
    n = next(_serial)
    customer = Customer(
        full_name=f"Deneme Müşteri {n}",
        phone=f"55500{n:05d}",
        kind=CustomerKind.PERSON,
        contact_consent=True,
        created_at=clock.now(),
    )
    session.add(customer)
    session.flush()
    vehicle = Vehicle(
        customer_id=customer.id,
        plate_normalized=f"34TST{n:03d}",
        brand="Deneme",
        model="Model",
        created_at=clock.now(),
    )
    session.add(vehicle)
    session.flush()
    return vehicle


def make_work_order(session, clock, advisor=None, technician=None):
    """Açık durumda bir iş emri: müşteri, araç ve kabul belgesiyle birlikte."""
    advisor = advisor or make_staff(session, Role.ADVISOR)
    vehicle = make_vehicle(session, clock)
    intake = Intake(
        vehicle_id=vehicle.id,
        received_by_id=advisor.id,
        plate_snapshot=vehicle.plate_normalized,
        km_in=84_200,
        complaint="Frenlerden ses geliyor.",
        handed_over_by="Deneme Müşteri",
        declaration_accepted=True,
        handed_over_at=clock.now(),
    )
    session.add(intake)
    session.flush()
    work_order = WorkOrder(
        number=f"IE-{next(_serial)}",
        intake_id=intake.id,
        vehicle_id=vehicle.id,
        advisor_id=advisor.id,
        technician_id=technician.id if technician else None,
        opened_at=clock.now(),
    )
    session.add(work_order)
    session.flush()
    return work_order


def make_line(session, clock, work_order, approval_status=ApprovalStatus.PROPOSED):
    approved = approval_status == ApprovalStatus.APPROVED
    line = LineItem(
        work_order_id=work_order.id,
        kind=LineKind.PART,
        description="Ön balata takımı",
        quantity_x100=100,
        unit="takım",
        unit_price_kurus=240_000,
        vat_rate=20,
        approval_status=approval_status,
        approval_channel=ApprovalChannel.LINK if approved else None,
        created_by_id=work_order.advisor_id,
        created_at=clock.now(),
    )
    session.add(line)
    session.flush()
    return line
