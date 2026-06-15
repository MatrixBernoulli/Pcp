"""Puertos (interfaces) que la capa de aplicación requiere de la infraestructura.

Definir estas interfaces aquí (y no en ``adapters/``) es lo que hace que la
arquitectura sea hexagonal: el dominio dicta el contrato y la infraestructura lo
implementa. Esto permite intercambiar el simulador bancario por un conector real
a la API SFA de un banco sin tocar la lógica de negocio.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from pcp.domain.account import BankAccount, Merchant
from pcp.domain.consent import Consent
from pcp.domain.money import Money
from pcp.domain.payment import Payment


@dataclass(frozen=True)
class TransferInstruction:
    """Instrucción de TEF que PCP envía al banco del pagador."""

    debtor_account: BankAccount
    creditor_account: BankAccount
    fee_collection_account: BankAccount
    gross: Money
    net: Money
    fee: Money
    reference: str
    payment_id: str


@dataclass(frozen=True)
class TransferResult:
    accepted: bool
    transfer_id: str | None = None
    settled: bool = False
    reason: str | None = None


@runtime_checkable
class BankConnector(Protocol):
    """Puerto hacia la red bancaria (real o simulada)."""

    def initiate_transfer(self, instruction: TransferInstruction) -> TransferResult: ...


@runtime_checkable
class Clock(Protocol):
    """Reloj inyectable: facilita pruebas deterministas de expiraciones."""

    def now(self): ...


class MerchantRepository(Protocol):
    def add(self, merchant: Merchant) -> None: ...
    def get(self, merchant_id: str) -> Merchant | None: ...
    def list(self) -> list[Merchant]: ...


class ConsentRepository(Protocol):
    def add(self, consent: Consent) -> None: ...
    def get(self, consent_id: str) -> Consent | None: ...
    def list(self) -> list[Consent]: ...


class PaymentRepository(Protocol):
    def add(self, payment: Payment) -> None: ...
    def get(self, payment_id: str) -> Payment | None: ...
    def get_by_idempotency_key(self, key: str) -> Payment | None: ...
    def list(self) -> list[Payment]: ...
