"""Veritabanında saklanan kod değerleri; her değerin tek sahibi bu modüldür.

Değerler veri şemasındaki "Kod değerleri" tablosudur (veri-semasi.md).
`models.py` CHECK kısıtlarını bu sınıflardan üretir. `repository` katmanı
`services`'i içe aktaramadığı için değerler burada durur; `services.access`
`Role`'ü, `services.workflow` `Status`'u yeniden dışa açar.
"""

from enum import StrEnum


class Role(StrEnum):
    MANAGER = "manager"
    ADVISOR = "advisor"
    TECHNICIAN = "technician"


class PromiseDefault(StrEnum):
    """Kabulde iş emrine yazılan teslim sözü (BR-28); İstanbul saatiyle."""

    NONE = "none"
    SAME_DAY_18 = "same_day_18"
    NEXT_DAY_12 = "next_day_12"
    NEXT_DAY_18 = "next_day_18"


class Status(StrEnum):
    OPEN = "open"
    DIAGNOSIS = "diagnosis"
    AWAITING_APPROVAL = "awaiting_approval"
    IN_PROGRESS = "in_progress"
    AWAITING_PARTS = "awaiting_parts"
    READY = "ready"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class ApprovalStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    DEFERRED = "deferred"


class ApprovalChannel(StrEnum):
    IN_PERSON = "in_person"
    LINK = "link"
    PHONE = "phone"


class SignerRole(StrEnum):
    """İmzayı atan kişinin rolü (BR-22, ADR-021): kabulde teslim eden, link
    onayında araç sahibi, teslimde teslim alan."""

    HANDED_OVER_BY = "handed_over_by"
    VEHICLE_OWNER = "vehicle_owner"
    RECEIVED_BY = "received_by"


class FindingColor(StrEnum):
    OK = "ok"
    SOON = "soon"
    URGENT = "urgent"


class LineKind(StrEnum):
    LABOR = "labor"
    PART = "part"


class PhotoAngle(StrEnum):
    FRONT = "front"
    REAR = "rear"
    LEFT = "left"
    RIGHT = "right"
    DAMAGE = "damage"
    FINDING = "finding"


class OdometerSource(StrEnum):
    INTAKE = "intake"
    DELIVERY = "delivery"


class CustomerKind(StrEnum):
    PERSON = "person"
    COMPANY = "company"


VAT_RATES = frozenset({0, 1, 10, 20})


class PaymentMethod(StrEnum):
    """Tahsilat yöntemi (BR-17)."""

    CASH = "cash"
    CARD = "card"
    TRANSFER = "transfer"
    CHEQUE_BOND = "cheque_bond"


class PaymentStatus(StrEnum):
    """İş emrinin ödeme durumu (KT-4)."""

    NO_AMOUNT = "no_amount"
    UNPAID = "unpaid"
    PARTIAL = "partial"
    PAID = "paid"


class AppointmentStatus(StrEnum):
    """Randevunun saklanan durumu (BR-19). "Gecikti" saklanmaz; başlangıcı
    geçmiş Bekleniyor randevudan hesaplanır."""

    EXPECTED = "expected"
    ARRIVED = "arrived"
    NO_SHOW = "no_show"


class SyncKind(StrEnum):
    """Telefon kuyruğundaki öğe türleri (BR-23, ADR-019). Durum geçişi bu
    türlerden biri değildir: geçiş çevrimdışı yapılamaz (Ç4)."""

    FINDING = "finding"
    TIMER_START = "timer_start"
    TIMER_PAUSE = "timer_pause"
    DONE = "done"


class SyncResult(StrEnum):
    SAVED = "saved"
    REJECTED = "rejected"


class SyncReason(StrEnum):
    """Red nedeni (KT-5): atama değişti, durum izin vermiyor, iş kuralı."""

    REASSIGNED = "reassigned"
    STATUS = "status"
    RULE = "rule"
