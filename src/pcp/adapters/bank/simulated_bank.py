"""Red bancaria simulada que implementa el puerto ``BankConnector``.

Modela el sistema interbancario chileno (BancoEstado, Banco de Chile, Santander,
BCI, Scotiabank, Itaú, etc.) como un conjunto de cuentas con saldo. Cada TEF
mueve fondos **dentro** de la red, por lo que el saldo total agregado es una
constante: esto permite probar la conservación de dinero de extremo a extremo.

La inyección de fallos (rechazos, fondos insuficientes, errores técnicos) es
determinista cuando se le pasa un ``random.Random`` con semilla fija.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from pcp.application.ports import TransferInstruction, TransferResult
from pcp.domain.account import BankAccount
from pcp.domain.identifiers import transfer_id

# Códigos de plaza referenciales de la banca chilena.
BANK_CODES = {
    "001": "Banco de Chile",
    "009": "Banco Internacional",
    "012": "BancoEstado",
    "016": "BCI",
    "027": "Corpbanca / Itaú",
    "037": "Santander",
    "039": "Itaú",
    "049": "Scotiabank",
    "051": "HSBC",
    "672": "Tenpo / Prepago",
}


@dataclass
class BankSimConfig:
    """Probabilidades de resultado del TEF (0..1)."""

    reject_rate: float = 0.0          # rechazo (fraude/riesgo)
    tech_failure_rate: float = 0.0    # acepta pero no liquida (timeout banco)


@dataclass
class SimulatedBankingNetwork:
    """Conector bancario simulado con contabilidad propia de saldos."""

    config: BankSimConfig = field(default_factory=BankSimConfig)
    rng: random.Random = field(default_factory=lambda: random.Random(1234))
    _balances: dict[str, int] = field(default_factory=dict)
    _transfers: list[dict] = field(default_factory=list)

    # -- Gestión de cuentas ----------------------------------------------
    def open_account(self, account: BankAccount, initial_balance: int = 0) -> None:
        self._balances.setdefault(account.key, 0)
        self._balances[account.key] += initial_balance

    def ensure_account(self, key: str) -> None:
        self._balances.setdefault(key, 0)

    def balance(self, account: BankAccount) -> int:
        return self._balances.get(account.key, 0)

    def total_balance(self) -> int:
        """Saldo agregado de la red. Invariante: constante tras cada TEF."""
        return sum(self._balances.values())

    # -- Puerto BankConnector --------------------------------------------
    def initiate_transfer(self, instruction: TransferInstruction) -> TransferResult:
        debtor_key = instruction.debtor_account.key
        creditor_key = instruction.creditor_account.key
        fee_key = instruction.fee_collection_account.key

        if debtor_key not in self._balances:
            return TransferResult(accepted=False, reason="cuenta de origen inexistente")

        # Fondos insuficientes -> rechazo, sin mover dinero.
        if self._balances[debtor_key] < instruction.gross.amount:
            return TransferResult(accepted=False, reason="fondos insuficientes")

        # Rechazo por riesgo/fraude (configurable).
        if self.rng.random() < self.config.reject_rate:
            return TransferResult(accepted=False, reason="rechazado por riesgo")

        tid = transfer_id()

        # Fallo técnico: el banco acepta la instrucción pero no liquida.
        if self.rng.random() < self.config.tech_failure_rate:
            return TransferResult(
                accepted=True, transfer_id=tid, settled=False, reason="timeout de liquidación"
            )

        # Liquidación: el movimiento es atómico y conserva el dinero.
        self.ensure_account(creditor_key)
        self.ensure_account(fee_key)
        self._balances[debtor_key] -= instruction.gross.amount
        self._balances[creditor_key] += instruction.net.amount
        self._balances[fee_key] += instruction.fee.amount
        self._transfers.append(
            {
                "transfer_id": tid,
                "payment_id": instruction.payment_id,
                "gross": instruction.gross.amount,
                "net": instruction.net.amount,
                "fee": instruction.fee.amount,
            }
        )
        return TransferResult(accepted=True, transfer_id=tid, settled=True)

    @property
    def transfers(self) -> list[dict]:
        return list(self._transfers)
