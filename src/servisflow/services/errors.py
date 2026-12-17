"""Servis katmanının hata türleri; mesajları kullanıcıya gösterilebilir.

`field`, hatanın ait olduğu istek alanıdır (ör. `plate`, `owner.phone`); ön yüz
mesajı o alanın altında gösterir. Alan yoksa mesaj formun genel uyarısıdır.
"""


class ServisFlowError(Exception):
    """Tüm iş kuralı hatalarının tabanı."""

    def __init__(self, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


class ValidationError(ServisFlowError):
    """Girdi bir iş kuralını ihlal ediyor (ör. BR-01 tutar aralığı)."""


class NotFoundError(ServisFlowError):
    """İstenen kayıt yok."""


class ConflictError(ServisFlowError):
    """İstek mevcut durumla çelişiyor (ör. aynı plaka, DONE işi düzenleme)."""


class DuplicateError(ConflictError):
    """Tekil bir değer zaten kayıtlı; var olan kaydın kimliği de taşınır.

    Ön yüz bu kimlikle var olan kayda bağlantı gösterir (FR-04: aynı plaka).
    """

    def __init__(self, message: str, *, field: str, existing_id: int) -> None:
        super().__init__(message, field=field)
        self.existing_id = existing_id


class AuthenticationError(ServisFlowError):
    """Giriş reddedildi. Mesaj, kullanıcı adının var olup olmadığını sızdırmaz."""


class PermissionDeniedError(ServisFlowError):
    """Rol bu eylemi yapamaz ya da kayıt bu personele ait değil (ADR-009)."""
