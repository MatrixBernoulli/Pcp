"""Agregado Consentimiento.

En el modelo de iniciación de pagos (Open Finance / SFA), antes de mover dinero
el pagador debe **autorizar** explícitamente al iniciador a instruir un pago
específico contra su cuenta. El consentimiento es de un solo uso para pagos
únicos: nace ``AWAITING_AUTHORISATION`` y se ``CONSUMED`` al ejecutar el pago.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .account import BankAccount
from .enums import CONSENT_TRANSITIONS, ConsentStatus
from .errors import ConsentExpired, InvalidStateTransition
from .identifiers import consent_id
from .money import Money


@dataclass
class Consent:
    """Consentimiento de iniciación de pago de monto fijo (single payment)."""

    merchant_id: str
    amount: Money
    debtor_account: BankAccount       # cuenta del pagador (origen de fondos)
    reference: str                    # referencia/glosa del cobro
    id: str = field(default_factory=consent_id)
    status: ConsentStatus = ConsentStatus.AWAITING_AUTHORISATION
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(minutes=15)
    )
    authorised_at: datetime | None = None
    history: list[tuple[ConsentStatus, datetime]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.history:
            self.history.append((self.status, self.created_at))

    # -- Transiciones -----------------------------------------------------
    def _transition(self, new_status: ConsentStatus, *, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        allowed = CONSENT_TRANSITIONS[self.status]
        if new_status not in allowed:
            raise InvalidStateTransition(
                f"Consentimiento {self.id}: transición ilegal {self.status.value} -> {new_status.value}"
            )
        self.status = new_status
        self.history.append((new_status, now))

    def authorise(self, *, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        if now >= self.expires_at:
            self._transition(ConsentStatus.EXPIRED, now=now)
            raise ConsentExpired(f"Consentimiento {self.id} expirado.")
        self._transition(ConsentStatus.AUTHORISED, now=now)
        self.authorised_at = now

    def consume(self, *, now: datetime | None = None) -> None:
        self._transition(ConsentStatus.CONSUMED, now=now)

    def reject(self, *, now: datetime | None = None) -> None:
        self._transition(ConsentStatus.REJECTED, now=now)

    def revoke(self, *, now: datetime | None = None) -> None:
        self._transition(ConsentStatus.REVOKED, now=now)

    def expire(self, *, now: datetime | None = None) -> None:
        self._transition(ConsentStatus.EXPIRED, now=now)

    # -- Predicados -------------------------------------------------------
    def is_expired(self, *, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)
        return now >= self.expires_at

    @property
    def is_authorised(self) -> bool:
        return self.status == ConsentStatus.AUTHORISED
