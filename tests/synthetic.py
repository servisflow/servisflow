"""NFR-11 için sentetik araç verisi (test planı: dış kütüphane eklenmez; NFR-12).

Adlar, telefonlar, plakalar ve şasi numaraları sıra numarasından türetilir;
gerçek kişi ya da araçla ilişkisi yoktur. Her müşterinin 2 aracı vardır.
Plaka ve şasi numarası sıra numarasına göre tekildir ve BR-04, BR-05'e uyar.
"""

from sqlalchemy import insert

from servisflow.repository.codes import CustomerKind
from servisflow.repository.models import Customer, Vehicle

FIRST_NAMES = ["Ayşe", "Işıl", "İsmail", "Çağrı", "Gökhan", "Şule", "Ömer", "Ümit"]
LAST_NAMES = ["Deneme", "Örnek", "Sınama", "Yılmazöz", "Kurgu", "Taslak"]
LETTERS = "ABCDEFGHJKLMNPRSTUVYZ"  # 21 harf; 21³ = 9.261 harf üçlüsü


def plate_for(n: int) -> str:
    """`n` için geçerli ve tekil bir Türk plakası: il kodu, 3 harf, 3 rakam."""
    province = 1 + n % 81
    serial = n // 1000
    letters = "".join(LETTERS[serial // 21**k % 21] for k in (2, 1, 0))
    return f"{province:02d}{letters}{n % 1000:03d}"


def vin_for(n: int) -> str:
    """`n` için 17 karakterlik, I, O ve Q içermeyen tekil şasi numarası."""
    return f"VF1RFB0{n:010d}"


def phone_for(n: int) -> str:
    return f"55{n:08d}"


def add_fleet(session, clock, vehicles: int = 10_000) -> None:
    """`vehicles` araç ve yarısı kadar müşteriyi toplu ekler."""
    now = clock.now()
    customers = vehicles // 2
    session.execute(
        insert(Customer),
        [
            {
                "id": n + 1,
                "full_name": f"{FIRST_NAMES[n % 8]} {LAST_NAMES[n % 6]} {n}",
                "phone": phone_for(n),
                "kind": CustomerKind.PERSON,
                "contact_consent": n % 3 == 0,
                "created_at": now,
            }
            for n in range(customers)
        ],
    )
    session.execute(
        insert(Vehicle),
        [
            {
                "customer_id": n % customers + 1,
                "plate_normalized": plate_for(n),
                "plate_foreign": False,
                "vin": vin_for(n),
                "brand": "Deneme",
                "model": f"Model {n % 40}",
                "model_year": 2000 + n % 26,
                "created_at": now,
            }
            for n in range(vehicles)
        ],
    )
    session.flush()
