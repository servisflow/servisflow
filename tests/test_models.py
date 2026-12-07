"""Veri şemasının CHECK ve tekillik kısıtları (veri-semasi.md, "Kısıtlar" tablosu).

Her satır geçerli bir kayıttan tek alanı bozar; veritabanı kaydı reddetmeli.
Beklenen sınırlar BR ve FR metninden alındı, koddan hesaplanmadı.
"""

from datetime import datetime, timedelta, timezone
from itertools import count

import pytest
from factories import make_staff, make_vehicle, make_work_order
from sqlalchemy import text, update
from sqlalchemy.exc import IntegrityError

from servisflow.repository.models import (
    Approval,
    ApprovalLink,
    CaptchaChallenge,
    Customer,
    Finding,
    Intake,
    LineItem,
    OdometerReading,
    Photo,
    SchemaVersion,
    ServiceSlip,
    ShopSettings,
    Signature,
    Staff,
    StaffSession,
    StatusChange,
    Vehicle,
    WorkOrder,
)

MB10 = 10 * 1024 * 1024
SIG_MAX = 200 * 1024  # ADR-021
CLOSED_AT = datetime(2026, 10, 22, 12, 0, tzinfo=timezone.utc)
_serial = count(1)


def staff_row(session, clock, **kw):
    return Staff(
        **{
            "full_name": "Deneme Kişi",
            "username": "deneme",
            "password_hash": "x",
            "role": "advisor",
            **kw,
        }
    )


def session_row(session, clock, **kw):
    now = clock.now()
    return StaffSession(
        **{
            "staff_id": make_staff(session).id,
            "token_hash": f"{next(_serial):064d}",
            "csrf_token": "c",
            "created_at": now,
            "expires_at": now + timedelta(hours=12),
            **kw,
        }
    )


def customer_row(session, clock, **kw):
    return Customer(
        **{
            "full_name": "Deneme Müşteri",
            "phone": "5550000001",
            "kind": "person",
            "contact_consent": False,
            "created_at": clock.now(),
            **kw,
        }
    )


def vehicle_row(session, clock, **kw):
    customer = customer_row(session, clock)
    session.add(customer)
    session.flush()
    return Vehicle(
        **{
            "customer_id": customer.id,
            "plate_normalized": f"34ABC{next(_serial):03d}",
            "vin": f"VF1AAAAAAAA{next(_serial):06d}",
            "brand": "Deneme",
            "model": "Model",
            "created_at": clock.now(),
            **kw,
        }
    )


def odometer_row(session, clock, **kw):
    return OdometerReading(
        **{
            "vehicle_id": make_vehicle(session, clock).id,
            "km": 84_200,
            "source": "intake",
            "read_at": clock.now(),
            **kw,
        }
    )


def intake_row(session, clock, **kw):
    return Intake(
        **{
            "vehicle_id": make_vehicle(session, clock).id,
            "received_by_id": make_staff(session).id,
            "plate_snapshot": "34ABC123",
            "km_in": 84_200,
            "complaint": "Frenlerden ses geliyor.",
            "handed_over_by": "Deneme Müşteri",
            "declaration_accepted": True,
            "handed_over_at": clock.now(),
            **kw,
        }
    )


def photo_row(session, clock, **kw):
    return Photo(
        **{
            "intake_id": make_work_order(session, clock).intake_id,
            "angle": "front",
            "data": b"jpeg",
            "size_bytes": 4,
            "created_at": clock.now(),
            **kw,
        }
    )


def work_order_row(session, clock, **kw):
    if "intake_id" not in kw:
        intake = intake_row(session, clock)
        session.add(intake)
        session.flush()
        kw["intake_id"] = intake.id
    if "vehicle_id" not in kw:
        kw["vehicle_id"] = session.get(Intake, kw["intake_id"]).vehicle_id
    return WorkOrder(
        **{
            "number": f"IE-T{next(_serial)}",
            "advisor_id": make_staff(session).id,
            "opened_at": clock.now(),
            **kw,
        }
    )


def finding_row(session, clock, **kw):
    return Finding(
        **{
            "work_order_id": make_work_order(session, clock).id,
            "technician_id": make_staff(session, "technician").id,
            "color": "urgent",
            "note": "Ön balata bitmiş.",
            "created_at": clock.now(),
            **kw,
        }
    )


def line_row(session, clock, **kw):
    work_order = make_work_order(session, clock)
    return LineItem(
        **{
            "work_order_id": work_order.id,
            "kind": "labor",
            "description": "Balata değişimi",
            "quantity_x100": 100,
            "unit": "saat",
            "unit_price_kurus": 150_000,
            "vat_rate": 20,
            "approval_status": "approved",
            "approval_channel": "link",
            "created_by_id": work_order.advisor_id,
            "created_at": clock.now(),
            **kw,
        }
    )


def link_row(session, clock, **kw):
    return ApprovalLink(
        **{
            "work_order_id": make_work_order(session, clock).id,
            "token_hash": f"{next(_serial):064d}",
            "token_seed": "s" * 43,
            "created_at": clock.now(),
            **kw,
        }
    )


def signature_row(session, clock, **kw):
    return Signature(
        **{
            "signer_name": "Deneme Müşteri",
            "signer_role": "vehicle_owner",
            "data": b"png",
            "size_bytes": 3,
            "sha256": "a" * 64,
            "signed_at": clock.now(),
            **kw,
        }
    )


def approval_row(session, clock, **kw):
    signature = signature_row(session, clock)
    session.add(signature)
    session.flush()
    return Approval(
        **{
            "work_order_id": make_work_order(session, clock).id,
            "channel": "link",
            "approver_name": "Deneme Müşteri",
            "declaration_accepted": True,
            "approved_total_kurus": 468_000,
            "signature_id": signature.id,
            "decided_at": clock.now(),
            **kw,
        }
    )


def slip_row(session, clock, **kw):
    signature = signature_row(session, clock, signer_role="received_by")
    session.add(signature)
    session.flush()
    work_order = make_work_order(session, clock)
    return ServiceSlip(
        **{
            "work_order_id": work_order.id,
            "signature_id": signature.id,
            "delivered_by_id": work_order.advisor_id,
            "km_out": 84_250,
            "received_by_name": "Deneme Müşteri",
            "declaration_accepted": True,
            "total_net_kurus": 390_000,
            "total_vat_kurus": 78_000,
            "total_kurus": 468_000,
            "delivered_at": clock.now(),
            **kw,
        }
    )


def status_change_row(session, clock, **kw):
    return StatusChange(
        **{
            "work_order_id": make_work_order(session, clock).id,
            "from_status": "open",
            "to_status": "diagnosis",
            "changed_at": clock.now(),
            **kw,
        }
    )


def settings_row(session, clock, **kw):
    return ShopSettings(
        **{
            "name": "Deneme Oto Servis",
            "phone": "5550000000",
            "address": "Deneme Mah. Örnek Sok. No: 1",
            "hourly_rate_kurus": 150_000,
            "default_vat_rate": 20,
            **kw,
        }
    )


def captcha_row(session, clock, **kw):
    return CaptchaChallenge(
        **{
            "token_hash": f"{next(_serial):064d}",
            "answer": 8,
            "expires_at": clock.now(),
            **kw,
        }
    )


def schema_version_row(session, clock, **kw):
    return SchemaVersion(**{"id": 2, "version": 1, **kw})


def _case(code, builder, **overrides):
    label = f"{builder.__name__}-{'-'.join(overrides)}"
    return pytest.param(builder, overrides, marks=pytest.mark.req(code), id=label)


BUILDERS = [
    staff_row,
    session_row,
    customer_row,
    vehicle_row,
    odometer_row,
    intake_row,
    photo_row,
    work_order_row,
    finding_row,
    line_row,
    link_row,
    signature_row,
    approval_row,
    slip_row,
    status_change_row,
    settings_row,
    captcha_row,
]


@pytest.mark.req("NFR-13")
@pytest.mark.parametrize("builder", BUILDERS, ids=lambda b: b.__name__)
def test_gecerli_kayit_kabul_edilir(session, clock, builder):
    session.add(builder(session, clock))
    session.flush()


INVALID = [
    _case("FR-02", staff_row, role="owner"),
    _case("FR-02", staff_row, username="ab"),
    _case("FR-02", staff_row, username="x" * 51),
    _case("FR-02", staff_row, full_name="  "),
    _case("FR-02", staff_row, full_name="x" * 101),
    _case("FR-02", staff_row, username=" " * 48 + "abc"),
    _case("FR-02", staff_row, full_name=" " * 100 + "A"),
    _case("FR-02", staff_row, role="technician", specialty=" "),
    _case("FR-02", staff_row, role="technician", specialty="x" * 51),
    _case("FR-02", staff_row, role="advisor", specialty="Fren"),
    _case("NFR-14", session_row, token_hash="a" * 63),
    _case("NFR-14", session_row, expires_at=CLOSED_AT - timedelta(days=1)),
    _case("BR-06", customer_row, phone="4550000001"),
    _case("BR-06", customer_row, phone="555000001"),
    _case("BR-06", customer_row, phone="55500000ab"),
    _case("BR-07", customer_row, kind="foundation"),
    _case("BR-07", customer_row, full_name=""),
    _case("BR-07", customer_row, full_name=" " * 100 + "A"),
    _case("BR-04", vehicle_row, plate_normalized="A"),
    _case("BR-04", vehicle_row, plate_normalized="A" * 13),
    _case("BR-05", vehicle_row, vin="VF1AAAAAAAA00000"),
    _case("BR-04", vehicle_row, plate_normalized="34abc123"),
    _case("BR-04", vehicle_row, plate_normalized="34 ABC 12"),
    _case("BR-04", vehicle_row, plate_normalized="34ÇAB12"),
    _case("BR-05", vehicle_row, vin="VF1AAAAAAAI000001"),
    _case("BR-05", vehicle_row, vin="VF1AAAAAAAO000001"),
    _case("BR-05", vehicle_row, vin="VF1AAAAAAAQ000001"),
    _case("BR-05", vehicle_row, vin="vf1aaaaaaaa000001"),
    _case("FR-04", vehicle_row, brand=" "),
    _case("FR-04", vehicle_row, brand="x" * 51),
    _case("FR-04", vehicle_row, model=""),
    _case("FR-04", vehicle_row, model="x" * 51),
    _case("FR-04", vehicle_row, color=" "),
    _case("FR-04", vehicle_row, color="x" * 31),
    _case("FR-04", vehicle_row, model_year=1899),
    _case("FR-04", vehicle_row, model_year=2101),
    _case("FR-04", vehicle_row, model_year=2019.5),
    _case("BR-08", odometer_row, km=-1),
    _case("BR-08", odometer_row, km=2_000_001),
    _case("BR-08", odometer_row, km=84_200.5),
    _case("BR-08", odometer_row, source="manual"),
    _case("BR-08", intake_row, km_in=2_000_001),
    _case("BR-08", intake_row, declaration_accepted=False),
    _case("BR-08", intake_row, complaint=" "),
    _case("BR-08", intake_row, complaint="x" * 1001),
    _case("BR-08", intake_row, complaint=" " * 1000 + "x"),
    _case("FR-05", intake_row, handed_over_by=" "),
    _case("FR-05", intake_row, handed_over_by="x" * 101),
    _case("BR-08", intake_row, km_reason=" "),
    _case("BR-08", intake_row, km_reason="x" * 201),
    _case("FR-05", photo_row, intake_id=None),
    _case("FR-05", photo_row, size_bytes=MB10 + 1),
    _case("FR-05", photo_row, angle="top"),
    _case("BR-12", work_order_row, status="paused"),
    _case("BR-12", work_order_row, status="delivered"),
    _case("BR-12", work_order_row, status="cancelled", closed_at=CLOSED_AT),
    _case("BR-12", work_order_row, closed_at=CLOSED_AT),
    _case("BR-13", finding_row, color="red"),
    _case("BR-13", finding_row, color="soon", note=None),
    _case("BR-13", finding_row, color="urgent", note="  "),
    _case("BR-09", line_row, kind="service"),
    _case("BR-02", line_row, quantity_x100=0),
    _case("BR-02", line_row, quantity_x100=100_001),
    _case("BR-02", line_row, kind="labor", quantity_x100=10_001),
    _case("FR-06", line_row, description=" "),
    _case("FR-06", line_row, description="x" * 201),
    _case("FR-06", line_row, unit=" "),
    _case("FR-06", line_row, unit="x" * 21),
    _case("BR-10", line_row, unit_price_kurus=None),
    _case("BR-02", line_row, quantity_x100=1.5),
    _case("BR-02", line_row, unit_price_kurus=99),
    _case("BR-02", line_row, unit_price_kurus=100_000_100),
    _case("BR-02", line_row, unit_price_kurus=150_050),
    _case("BR-03", line_row, vat_rate=18),
    _case("BR-09", line_row, approval_status="declined"),
    _case("BR-09", line_row, approval_channel=None),
    _case("BR-09", line_row, approval_channel="email"),
    _case("BR-10", approval_row, approved_total_kurus=-1),
    _case("BR-10", approval_row, channel="in_person"),
    _case("FR-13", approval_row, channel="phone"),
    _case("BR-22", approval_row, signature_id=None),
    _case("BR-22", approval_row, declaration_accepted=False),
    _case("FR-12", approval_row, approver_name=" "),
    _case("FR-12", approval_row, approver_name="x" * 101),
    _case("BR-11", link_row, token_hash="kisa"),
    _case("BR-11", link_row, token_seed="kisa"),
    _case("BR-22", signature_row, signer_role="customer"),
    _case("BR-22", signature_row, signer_name=" "),
    _case("FR-19", signature_row, size_bytes=0, data=b""),
    _case("FR-19", signature_row, size_bytes=4),
    _case("FR-19", signature_row, size_bytes=SIG_MAX + 1, data=b"x" * (SIG_MAX + 1)),
    _case("FR-19", signature_row, sha256="kisa"),
    _case("BR-14", slip_row, total_kurus=468_001),
    _case("BR-14", slip_row, declaration_accepted=False),
    _case("BR-14", slip_row, km_out=-1),
    _case("BR-14", slip_row, km_out=2_000_001),
    _case("BR-14", slip_row, km_out=84_250.5),
    _case("BR-22", slip_row, received_by_name=" "),
    _case("BR-22", slip_row, received_by_name="x" * 101),
    _case("BR-26", slip_row, next_service_km=84_250),
    _case("BR-26", slip_row, next_service_km=2_000_001),
    _case("BR-26", slip_row, next_service_km=90_000.5),
    _case(
        "BR-14",
        slip_row,
        total_net_kurus=-100,
        total_vat_kurus=0,
        total_kurus=-100,
    ),
    _case(
        "BR-14",
        slip_row,
        total_net_kurus=390_000,
        total_vat_kurus=-1,
        total_kurus=389_999,
    ),
    _case(
        "BR-14",
        slip_row,
        total_net_kurus=390_000.5,
        total_vat_kurus=78_000,
        total_kurus=468_000.5,
    ),
    _case("FR-07", status_change_row, to_status="paused"),
    _case("FR-07", status_change_row, from_status="paused"),
    _case("FR-02", settings_row, id=2),
    _case("BR-02", settings_row, hourly_rate_kurus=150_050),
    _case("BR-03", settings_row, default_vat_rate=18),
    _case("FR-02", settings_row, name=" "),
    _case("FR-02", settings_row, name="x" * 101),
    _case("FR-02", settings_row, address=""),
    _case("FR-02", settings_row, address="x" * 201),
    _case("FR-02", settings_row, phone="0212555000"),
    _case("FR-02", settings_row, phone="212555000"),
    _case("FR-02", settings_row, phone="21255500AB"),
    _case("FR-02", settings_row, city_district=" "),
    _case("FR-02", settings_row, city_district="x" * 101),
    _case("FR-02", settings_row, legal_name=" "),
    _case("FR-02", settings_row, legal_name="x" * 201),
    _case("FR-02", settings_row, tax_office=" "),
    _case("FR-02", settings_row, tax_office="x" * 101),
    _case("BR-20", settings_row, vkn="123456789"),
    _case("BR-20", settings_row, vkn="12345678AB"),
    _case("BR-29", settings_row, invoice_prefix="SF"),
    _case("BR-29", settings_row, invoice_prefix="SFAB"),
    _case("BR-29", settings_row, invoice_prefix="sfa"),
    _case("BR-28", settings_row, promise_default="tomorrow"),
    _case("FR-01", captcha_row, token_hash="kisa"),
    _case("FR-01", captcha_row, answer=-1),
    _case("FR-01", captcha_row, answer=100),
    _case("FR-01", captcha_row, answer=8.5),
    _case("NFR-13", schema_version_row),
]


@pytest.mark.parametrize("builder, overrides", INVALID)
def test_kisiti_bozan_kayit_reddedilir(session, clock, builder, overrides):
    session.add(builder(session, clock, **overrides))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    "overrides",
    [
        {"kind": "part", "quantity_x100": 100_000, "unit": "x" * 20},
        {"kind": "labor", "quantity_x100": 10_000, "description": "x" * 200},
        {
            "approval_status": "proposed",
            "approval_channel": None,
            "unit_price_kurus": None,
        },
    ],
)
def test_sinirdaki_kalem_kabul_edilir(session, clock, overrides):
    """1.000 birim parça, 100 saat işçilik ve fiyatsız öneri geçerlidir."""
    session.add(line_row(session, clock, **overrides))
    session.flush()


@pytest.mark.req("FR-02")
def test_teknisyen_uzmanligi_ve_servisin_fatura_bilgileri_kabul_edilir(session, clock):
    """Uzmanlık yalnız teknisyende; fatura bilgileri, il ve ilçe isteğe bağlıdır."""
    technician = staff_row(
        session, clock, role="technician", specialty="x" * 50, username="usta"
    )
    settings = settings_row(
        session,
        clock,
        city_district="İstanbul / Kadıköy",
        legal_name="x" * 200,
        tax_office="Kadıköy",
        vkn="1234567890",
        invoice_prefix="SF1",
        promise_default="next_day_18",
        updated_by_id=None,
        updated_at=clock.now(),
    )
    session.add(technician)
    session.flush()
    settings.updated_by_id = technician.id
    session.add(settings)
    session.flush()


def test_fotograf_hem_kabule_hem_bulguya_baglanamaz(session, clock):
    finding = finding_row(session, clock)
    session.add(finding)
    session.flush()
    session.add(photo_row(session, clock, finding_id=finding.id))
    with pytest.raises(IntegrityError):
        session.flush()


UNIQUE = [
    _case("FR-02", staff_row, username=None),
    _case("NFR-14", session_row, token_hash=None),
    _case("BR-04", vehicle_row, plate_normalized=None),
    _case("BR-05", vehicle_row, vin=None),
    _case("BR-12", work_order_row, intake_id=None),
    _case("BR-12", work_order_row, number=None),
    _case("BR-11", link_row, token_hash=None),
    _case("BR-11", link_row, work_order_id=None),
    _case("BR-14", slip_row, work_order_id=None),
    _case("BR-22", slip_row, signature_id=None),
    _case("FR-01", captcha_row, token_hash=None),
]


@pytest.mark.parametrize("builder, field", UNIQUE)
def test_tekil_alan_ikinci_kez_kullanilamaz(session, clock, builder, field):
    (name,) = field.keys()
    first = builder(session, clock)
    session.add(first)
    session.flush()
    session.add(builder(session, clock, **{name: getattr(first, name)}))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.req("BR-08")
def test_is_emrinin_araci_kabulun_araciyla_ayni_olmali(session, clock):
    other = make_vehicle(session, clock)
    session.add(work_order_row(session, clock, vehicle_id=other.id))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.req("BR-08")
def test_aracin_ikinci_acik_is_emri_reddedilir(session, clock):
    first = make_work_order(session, clock)
    second = intake_row(session, clock, vehicle_id=first.vehicle_id)
    session.add(second)
    session.flush()
    session.add(work_order_row(session, clock, intake_id=second.id))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.req("BR-08")
@pytest.mark.parametrize("status", ["delivered", "cancelled"])
def test_kapanmis_is_emrinin_aracina_yeni_is_emri_acilir(session, clock, status):
    first = make_work_order(session, clock)
    session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == first.id)
        .values(status=status, closed_at=CLOSED_AT, cancel_reason="Deneme")
    )
    second = intake_row(session, clock, vehicle_id=first.vehicle_id)
    session.add(second)
    session.flush()
    session.add(work_order_row(session, clock, intake_id=second.id))
    session.flush()


@pytest.mark.req("BR-22")
@pytest.mark.parametrize(
    "statement", ["UPDATE signature SET signer_name = 'X'", "DELETE FROM signature"]
)
def test_kayitli_imza_degistirilemez_ve_silinemez(session, clock, statement):
    """ADR-021: tetikleyici imzadaki güncellemeyi ve silmeyi reddeder."""
    session.add(signature_row(session, clock))
    session.flush()
    with pytest.raises(IntegrityError):
        session.execute(text(statement))


@pytest.mark.req("FR-13")
def test_telefonla_karar_imzasiz_ve_kaydedenli_kabul_edilir(session, clock):
    recorder = make_staff(session)
    session.add(
        approval_row(
            session,
            clock,
            channel="phone",
            signature_id=None,
            declaration_accepted=False,
            recorded_by_id=recorder.id,
        )
    )
    session.flush()
