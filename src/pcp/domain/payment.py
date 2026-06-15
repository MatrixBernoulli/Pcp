"""Agregado Pago (orden de iniciación) y desglose de tarifas."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .account import BankAccount
from .enums import PAYMENT_TRANSITIONS, PaymentRail, PaymentStatus
from .errors import InvalidAmount, InvalidStateTransition
from .identifiers import payment_id
from .money import Money


@dataclass(frozen=True)
class FeeBreakdown:
    """Desglose económico de un pago.

    Invariante: ``gross == net + fee``. Esta igualdad es la base de la
    conservación de dinero verificada por el motor de simulación.
    """

    gross: Money       # monto que paga el pagador
    fee: Money         # comisión que retiene PCP
    net: Money         # monto que recibe el comercio

    def __post_init__(self) -> None:
        if self.fee.amount < 0:
            raise InvalidAmount("La comisión no puede ser negativa.")
        if self.net.amount < 0:
            raise InvalidAmount("El neto no puede ser negativo.")
        if self.gross != self.net + self.fee:
            raise InvalidAmount(
                f"Desglose inconsistente: bruto {self.gross} != neto {self.net} + comisión {self.fee}"
            )


@dataclass
class Payment:
    """Orden de pago iniciada por PCP en nombre del pagador hacia el comercio."""

    consent_id: str
    merchant_id: str
    debtor_account: BankAccount
    creditor_account: BankAccount
    fees: FeeBreakdown
    rail: PaymentRail = PaymentRail.TEF
    id: str = field(default_factory=payment_id)
    status: PaymentStatus = PaymentStatus.PENDING
    idempotency_key: str | None = None
    bank_transfer_id: str | None = None
    failure_reason: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    settled_at: datetime | None = None
    history: list[tuple[PaymentStatus, datetime]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.history:
            self.history.append((self.status, self.created_at))

    @property
    def amount(self) -> Money:
        return self.fees.gross

    def _transition(self, new_status: PaymentStatus, *, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        allowed = PAYMENT_TRANSITIONS[self.status]
        if new_status not in allowed:
            raise InvalidStateTransition(
                f"Pago {self.id}: transición ilegal {self.status.value} -> {new_status.value}"
            )
        self.status = new_status
        self.history.append((new_status, now))

    def authorise(self, bank_transfer_id: str, *, now: datetime | None = None) -> None:
        self.bank_transfer_id = bank_transfer_id
        self._transition(PaymentStatus.AUTHORISED, now=now)

    def settle(self, *, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        self._transition(PaymentStatus.SETTLED, now=now)
        self.settled_at = now

    def reject(self, reason: str, *, now: datetime | None = None) -> None:
        self.failure_reason = reason
        self._transition(PaymentStatus.REJECTED, now=now)

    def fail(self, reason: str, *, now: datetime | None = None) -> None:
        self.failure_reason = reason
        self._transition(PaymentStatus.FAILED, now=now)

    def reverse(self, reason: str, *, now: datetime | None = None) -> None:
        self.failure_reason = reason
        self._transition(PaymentStatus.REVERSED, now=now)

    @property
    def is_settled(self) -> bool:
        return self.status == PaymentStatus.SETTLED
