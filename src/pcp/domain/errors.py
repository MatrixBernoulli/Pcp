"""Errores de dominio.

Se mantienen separados de las excepciones de infraestructura para que la
capa de aplicación pueda traducirlos a respuestas HTTP coherentes.
"""

from __future__ import annotations


class DomainError(Exception):
    """Error base para todas las violaciones de reglas de negocio."""

    code = "domain_error"


class ValidationError(DomainError):
    code = "validation_error"


class InvalidRut(ValidationError):
    code = "invalid_rut"


class CurrencyMismatch(ValidationError):
    code = "currency_mismatch"


class InvalidAmount(ValidationError):
    code = "invalid_amount"


class InvalidStateTransition(DomainError):
    """Se intentó una transición no permitida en una máquina de estados."""

    code = "invalid_state_transition"


class ConsentExpired(DomainError):
    code = "consent_expired"


class ConsentNotAuthorised(DomainError):
    code = "consent_not_authorised"


class PaymentRejected(DomainError):
    code = "payment_rejected"


class InsufficientFunds(DomainError):
    code = "insufficient_funds"


class AccountNotFound(DomainError):
    code = "account_not_found"


class DuplicateIdempotencyKey(DomainError):
    """La misma clave de idempotencia se usó con un cuerpo distinto."""

    code = "idempotency_conflict"
