"""Cuentas bancarias y comercios (merchants)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from .errors import ValidationError
from .identifiers import merchant_id
from .rut import Rut


class AccountType(str, Enum):
    CUENTA_CORRIENTE = "CUENTA_CORRIENTE"
    CUENTA_VISTA = "CUENTA_VISTA"
    CUENTA_RUT = "CUENTA_RUT"
    CUENTA_AHORRO = "CUENTA_AHORRO"


@dataclass(frozen=True)
class BankAccount:
    """Identificación de una cuenta para el destino/origen de un TEF."""

    bank_code: str           # código de plaza del banco (p. ej. "012" BancoEstado)
    account_number: str
    account_type: AccountType
    holder_rut: Rut
    holder_name: str

    def __post_init__(self) -> None:
        if not self.bank_code:
            raise ValidationError("bank_code es obligatorio.")
        if not self.account_number:
            raise ValidationError("account_number es obligatorio.")

    @property
    def key(self) -> str:
        """Clave única de cuenta dentro de la red simulada."""
        return f"{self.bank_code}:{self.account_number}"


@dataclass
class Merchant:
    """Comercio adherido que recibe cobros a través de PCP."""

    legal_name: str
    rut: Rut
    payout_account: BankAccount
    fee_plan: str = "standard"
    id: str = field(default_factory=merchant_id)
    active: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def deactivate(self) -> None:
        self.active = False
