"""Ledger de partida doble: la columna vertebral de la consistencia financiera.

Convención de signos
---------------------
Cada línea lleva un monto **firmado** en pesos:

    monto > 0  -> DEBE  (debit)
    monto < 0  -> HABER (credit)

Un asiento (``JournalEntry``) es válido solo si la suma de sus líneas es 0.
Como todo asiento está balanceado, el sistema completo cumple en todo momento la
invariante global:

    suma de TODAS las líneas de TODOS los asientos == 0

Esa igualdad es lo que el motor de simulación verifica para demostrar que la
infraestructura no crea ni destruye dinero.

Plan de cuentas (por prefijo)
-----------------------------
    clearing:<cuenta_pagador>   activo de compensación (entran fondos del pagador)
    payout:<merchant_id>        pagos abonados al comercio (haber)
    revenue:pcp_fees            ingresos por comisiones de PCP (haber)
    reversal:<...>              contrapartidas de reversos/contracargos
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from pcp.domain.errors import DomainError
from pcp.domain.identifiers import journal_id
from pcp.domain.payment import Payment


class UnbalancedEntry(DomainError):
    code = "unbalanced_journal_entry"


@dataclass(frozen=True)
class LedgerLine:
    account: str
    amount: int          # firmado: + DEBE, - HABER
    memo: str = ""


@dataclass(frozen=True)
class JournalEntry:
    payment_id: str
    lines: tuple[LedgerLine, ...]
    memo: str = ""
    id: str = field(default_factory=journal_id)
    posted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if not self.lines:
            raise UnbalancedEntry("Un asiento debe tener al menos una línea.")
        total = sum(line.amount for line in self.lines)
        if total != 0:
            raise UnbalancedEntry(
                f"Asiento {self.id} descuadrado: suma de líneas = {total} (debe ser 0)."
            )


class DoubleEntryLedger:
    """Libro mayor en memoria con verificación de invariantes."""

    REVENUE_ACCOUNT = "revenue:pcp_fees"

    def __init__(self) -> None:
        self._entries: list[JournalEntry] = []
        self._posted_for: set[str] = set()   # payment_ids ya asentados (anti-duplicado)

    # -- Escritura --------------------------------------------------------
    def post(self, entry: JournalEntry) -> None:
        self._entries.append(entry)

    def record_settlement(self, payment: Payment) -> JournalEntry:
        """Genera y registra el asiento de una liquidación exitosa.

        Es idempotente a nivel de pago: si el pago ya fue asentado, lo ignora
        para no duplicar movimientos (segunda barrera además de la idempotency
        key del servicio).
        """
        if payment.id in self._posted_for:
            # Ya contabilizado; devolver el asiento existente.
            for e in self._entries:
                if e.payment_id == payment.id:
                    return e
        fees = payment.fees
        debtor = payment.debtor_account.key
        lines = (
            LedgerLine(f"clearing:{debtor}", fees.gross.amount, "fondos del pagador"),
            LedgerLine(f"payout:{payment.merchant_id}", -fees.net.amount, "abono al comercio"),
            LedgerLine(self.REVENUE_ACCOUNT, -fees.fee.amount, "comisión PCP"),
        )
        entry = JournalEntry(
            payment_id=payment.id,
            lines=lines,
            memo=f"Liquidación TEF pago {payment.id}",
        )
        self.post(entry)
        self._posted_for.add(payment.id)
        return entry

    def record_reversal(self, payment: Payment) -> JournalEntry:
        """Reversa contable de un pago liquidado (contracargo)."""
        fees = payment.fees
        debtor = payment.debtor_account.key
        lines = (
            LedgerLine(f"clearing:{debtor}", -fees.gross.amount, "reverso fondos"),
            LedgerLine(f"payout:{payment.merchant_id}", fees.net.amount, "reverso abono"),
            LedgerLine(self.REVENUE_ACCOUNT, fees.fee.amount, "reverso comisión"),
        )
        entry = JournalEntry(
            payment_id=payment.id,
            lines=lines,
            memo=f"Reverso pago {payment.id}",
        )
        self.post(entry)
        return entry

    # -- Lectura / consistencia ------------------------------------------
    @property
    def entries(self) -> list[JournalEntry]:
        return list(self._entries)

    @property
    def settlement_count(self) -> int:
        """Cantidad de pagos distintos asentados como liquidación."""
        return len(self._posted_for)

    def balance(self, account: str) -> int:
        return sum(l.amount for e in self._entries for l in e.lines if l.account == account)

    def trial_balance(self) -> dict[str, int]:
        balances: dict[str, int] = {}
        for entry in self._entries:
            for line in entry.lines:
                balances[line.account] = balances.get(line.account, 0) + line.amount
        return balances

    def total_by_prefix(self, prefix: str) -> int:
        return sum(
            l.amount
            for e in self._entries
            for l in e.lines
            if l.account.startswith(prefix)
        )

    def global_sum(self) -> int:
        """Suma de todas las líneas. Debe ser exactamente 0."""
        return sum(l.amount for e in self._entries for l in e.lines)

    def is_balanced(self) -> bool:
        return self.global_sum() == 0

    def total_revenue(self) -> int:
        """Ingresos por comisiones (saldo acreedor expresado en positivo)."""
        return -self.balance(self.REVENUE_ACCOUNT)
