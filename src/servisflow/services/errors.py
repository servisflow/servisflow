"""Servis katmanının hata türleri; mesajları kullanıcıya gösterilebilir."""


class ServisFlowError(Exception):
    """Tüm iş kuralı hatalarının tabanı."""


class ValidationError(ServisFlowError):
    """Girdi bir iş kuralını ihlal ediyor (ör. BR-01 tutar aralığı)."""


class NotFoundError(ServisFlowError):
    """İstenen kayıt yok."""


class ConflictError(ServisFlowError):
    """İstek mevcut durumla çelişiyor (ör. aynı plaka, DONE işi düzenleme)."""


class AuthenticationError(ServisFlowError):
    """Giriş reddedildi. Mesaj, kullanıcı adının var olup olmadığını sızdırmaz."""


class PermissionDeniedError(ServisFlowError):
    """Rol bu eylemi yapamaz ya da kayıt bu personele ait değil (ADR-009)."""
