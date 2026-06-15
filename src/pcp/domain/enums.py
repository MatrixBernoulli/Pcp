"""Enumeraciones y máquinas de estado del dominio.

Las transiciones permitidas se declaran explícitamente para que cualquier
movimiento ilegal sea detectado de inmediato (consistencia de estado).
"""

from __future__ import annotations

from enum import Enum


class ConsentStatus(str, Enum):
    """Ciclo de vida de un consentimiento de iniciación de pago (modelo SFA)."""

    AWAITING_AUTHORISATION = "AWAITING_AUTHORISATION"
    AUTHORISED = "AUTHORISED"
    CONSUMED = "CONSUMED"
    REJECTED = "REJECTED"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


CONSENT_TRANSITIONS: dict[ConsentStatus, set[ConsentStatus]] = {
    ConsentStatus.AWAITING_AUTHORISATION: {
        ConsentStatus.AUTHORISED,
        ConsentStatus.REJECTED,
        ConsentStatus.EXPIRED,
        ConsentStatus.REVOKED,
    },
    ConsentStatus.AUTHORISED: {
        ConsentStatus.CONSUMED,
        ConsentStatus.REVOKED,
        ConsentStatus.EXPIRED,
        ConsentStatus.REJECTED,
    },
    # Estados terminales: sin transiciones de salida.
    ConsentStatus.CONSUMED: set(),
    ConsentStatus.REJECTED: set(),
    ConsentStatus.REVOKED: set(),
    ConsentStatus.EXPIRED: set(),
}

CONSENT_TERMINAL = {
    ConsentStatus.CONSUMED,
    ConsentStatus.REJECTED,
    ConsentStatus.REVOKED,
    ConsentStatus.EXPIRED,
}


class PaymentStatus(str, Enum):
    """Ciclo de vida de una orden de pago iniciada."""

    PENDING = "PENDING"          # creada, a la espera de ejecución del TEF
    AUTHORISED = "AUTHORISED"    # el banco aceptó la instrucción
    SETTLED = "SETTLED"          # fondos abonados al comercio
    FAILED = "FAILED"            # error técnico/operativo del banco
    REJECTED = "REJECTED"        # rechazada (fondos insuficientes, fraude, etc.)
    REVERSED = "REVERSED"        # liquidada y luego revertida (contracargo)


PAYMENT_TRANSITIONS: dict[PaymentStatus, set[PaymentStatus]] = {
    PaymentStatus.PENDING: {
        PaymentStatus.AUTHORISED,
        PaymentStatus.REJECTED,
        PaymentStatus.FAILED,
    },
    PaymentStatus.AUTHORISED: {
        PaymentStatus.SETTLED,
        PaymentStatus.FAILED,
        PaymentStatus.REJECTED,
    },
    PaymentStatus.SETTLED: {
        PaymentStatus.REVERSED,
    },
    PaymentStatus.FAILED: set(),
    PaymentStatus.REJECTED: set(),
    PaymentStatus.REVERSED: set(),
}

PAYMENT_TERMINAL = {
    PaymentStatus.SETTLED,
    PaymentStatus.FAILED,
    PaymentStatus.REJECTED,
    PaymentStatus.REVERSED,
}


class PaymentRail(str, Enum):
    """Riel de pago. En Chile el TEF (transferencia) es el medio nativo del IP."""

    TEF = "TEF"            # Transferencia Electrónica de Fondos (mismo día)
    LBTR = "LBTR"          # Liquidación Bruta en Tiempo Real (alto valor)
