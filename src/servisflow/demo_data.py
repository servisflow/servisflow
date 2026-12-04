"""Sentetik demo verisi (ADR-014, NFR-12).

Kullanım: python -m servisflow.demo_data
Veriler gereksinimlerdeki örnek senaryodan türetildi ve uydurmadır. Sistemde
personel varsa hiçbir şey değiştirilmez. İş emri açılmaz: kabul ve durum
geçişleri UC-03 ve UC-04'ün servisleriyle gelir.
"""

import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from servisflow.repository.codes import CustomerKind, Role
from servisflow.repository.db import (
    SchemaMismatchError,
    make_engine,
    make_session_factory,
    prepare_database,
)
from servisflow.repository.models import Customer, ShopSettings, Staff, Vehicle
from servisflow.services.auth import hash_password
from servisflow.services.clock import Clock, SystemClock

DEMO_PASSWORD = "demo-parola-2026"
SHOP = {
    "name": "Örnek Oto Servis",
    "phone": "5550000000",
    "address": "Deneme Mah. Örnek Sok. No: 1, İstanbul",
    "hourly_rate_kurus": 150_000,
    "default_vat_rate": 20,
}
STAFF = [
    ("Deniz Örnek", "yonetici", Role.MANAGER),
    ("Murat Örnek", "murat", Role.ADVISOR),
    ("Hasan Örnek", "hasan", Role.TECHNICIAN),
    ("Ayşe Örnek", "ayse", Role.TECHNICIAN),
]
CUSTOMERS = [
    (
        "Elif Örnek",
        "5550000001",
        CustomerKind.PERSON,
        [("34ABC123", "Fiat", "Egea", 2019, "Beyaz")],
    ),
    (
        "Örnek Lojistik Ltd.",
        "5550000002",
        CustomerKind.COMPANY,
        [("06DEF456", "Ford", "Transit", 2021, "Gri")],
    ),
]


def load(session: Session, clock: Clock) -> bool:
    """Demo verisini yazar; personel zaten varsa dokunmaz ve False döner."""
    if session.scalar(select(func.count()).select_from(Staff)):
        return False
    session.add(ShopSettings(**SHOP))
    password_hash = hash_password(DEMO_PASSWORD)
    for full_name, username, role in STAFF:
        session.add(
            Staff(
                full_name=full_name,
                username=username,
                password_hash=password_hash,
                role=role,
            )
        )
    now = clock.now()
    for full_name, phone, kind, vehicles in CUSTOMERS:
        customer = Customer(
            full_name=full_name,
            phone=phone,
            kind=kind,
            contact_consent=True,
            created_at=now,
        )
        session.add(customer)
        session.flush()
        for plate, brand, model, year, color in vehicles:
            session.add(
                Vehicle(
                    customer_id=customer.id,
                    plate_normalized=plate,
                    brand=brand,
                    model=model,
                    model_year=year,
                    color=color,
                    created_at=now,
                )
            )
    session.flush()
    return True


def main() -> int:
    engine = make_engine()
    try:
        prepare_database(engine)
        with make_session_factory(engine).begin() as session:
            created = load(session, SystemClock())
    except SchemaMismatchError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    if not created:
        print("Demo verisi zaten yüklü; hiçbir şey değiştirilmedi.")
        return 0
    users = ", ".join(username for _, username, _ in STAFF)
    print(f"Demo verisi yüklendi. Kullanıcılar: {users}. Parola: {DEMO_PASSWORD}")
    return 0


if __name__ == "__main__":
    # Windows boruyu ve dosyayı ANSI kod sayfasıyla açar; Türkçe mesaj yazılamaz.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
