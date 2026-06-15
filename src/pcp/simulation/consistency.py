"""Verificación de invariantes de consistencia de la infraestructura.

Estas comprobaciones son la prueba objetiva de que el sistema es coherente: el
dinero se conserva, la contabilidad cuadra, no hay duplicados y las máquinas de
estado terminan en estados compatibles entre sí.
"""

from __future__ import annotations

from dataclasses import dataclass

from pcp.adapters.bank.simulated_bank import SimulatedBankingNetwork
from pcp.adapters.ledger.double_entry import DoubleEntryLedger
from pcp.container import Container
from pcp.domain.enums import ConsentStatus, PaymentStatus


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str

    def __str__(self) -> str:  # pragma: no cover - cosmético
        mark = "✓" if self.passed else "✗"
        return f"  {mark}  {self.name}: {self.detail}"


@dataclass(frozen=True)
class ConsistencyReport:
    checks: list[Check]

    @property
    def ok(self) -> bool:
        return all(c.passed for c in self.checks)

    def __str__(self) -> str:  # pragma: no cover - cosmético
        head = "CONSISTENCIA OK" if self.ok else "INCONSISTENCIA DETECTADA"
        body = "\n".join(str(c) for c in self.checks)
        return f"{head}\n{body}"


def run_consistency_checks(container: Container, *, initial_bank_total: int) -> ConsistencyReport:
    ledger: DoubleEntryLedger = container.ledger
    bank: SimulatedBankingNetwork = container.bank
    payments = container.payments.list()
    consents = {c.id: c for c in container.consents.list()}

    settled = [p for p in payments if p.status == PaymentStatus.SETTLED]
    failed = [p for p in payments if p.status == PaymentStatus.FAILED]
    rejected = [p for p in payments if p.status == PaymentStatus.REJECTED]

    gross_sum = sum(p.fees.gross.amount for p in settled)
    net_sum = sum(p.fees.net.amount for p in settled)
    fee_sum = sum(p.fees.fee.amount for p in settled)

    checks: list[Check] = []

    # 1) El ledger de partida doble está globalmente balanceado.
    checks.append(
        Check(
            "ledger_partida_doble_balanceado",
            ledger.is_balanced(),
            f"suma global de líneas = {ledger.global_sum()} (esperado 0)",
        )
    )

    # 2) La red bancaria conserva el dinero (no se crea ni destruye).
    final_total = bank.total_balance()
    checks.append(
        Check(
            "conservacion_de_dinero_en_red",
            final_total == initial_bank_total,
            f"saldo total: inicial {initial_bank_total:,} == final {final_total:,}",
        )
    )

    # 3) Ingresos por comisiones coherentes en las tres fuentes.
    revenue_ledger = ledger.total_revenue()
    revenue_bank = bank.balance(container.fee_account)
    checks.append(
        Check(
            "ingresos_comision_consistentes",
            revenue_ledger == fee_sum == revenue_bank,
            f"ledger {revenue_ledger:,} == pagos {fee_sum:,} == cuenta PCP {revenue_bank:,}",
        )
    )

    # 4) Desglose agregado: bruto == neto + comisión.
    checks.append(
        Check(
            "desglose_bruto_neto_comision",
            gross_sum == net_sum + fee_sum,
            f"bruto {gross_sum:,} == neto {net_sum:,} + comisión {fee_sum:,}",
        )
    )

    # 5) Un asiento por liquidación, sin duplicados.
    checks.append(
        Check(
            "sin_asientos_duplicados",
            ledger.settlement_count == len(settled),
            f"asientos de liquidación {ledger.settlement_count} == pagos liquidados {len(settled)}",
        )
    )

    # 6) Coherencia entre estado del pago y estado del consentimiento.
    incoherentes = []
    for p in settled:
        if consents[p.consent_id].status != ConsentStatus.CONSUMED:
            incoherentes.append(p.id)
    for p in failed + rejected:
        if consents[p.consent_id].status != ConsentStatus.REJECTED:
            incoherentes.append(p.id)
    checks.append(
        Check(
            "coherencia_pago_consentimiento",
            not incoherentes,
            f"{len(incoherentes)} incoherencias" if incoherentes else "todos los estados coherentes",
        )
    )

    # 7) Conteo total reconcilia con la suma de estados terminales.
    total = len(payments)
    terminal = len(settled) + len(failed) + len(rejected)
    checks.append(
        Check(
            "conteo_pagos_reconcilia",
            total == terminal,
            f"creados {total} == liquidados {len(settled)} + fallidos {len(failed)} + rechazados {len(rejected)}",
        )
    )

    # 8) Conciliación de abonos por comercio (banco vs. ledger).
    payout_ledger = -ledger.total_by_prefix("payout:")
    checks.append(
        Check(
            "conciliacion_payout_comercios",
            payout_ledger == net_sum,
            f"abonos en ledger {payout_ledger:,} == neto liquidado {net_sum:,}",
        )
    )

    return ConsistencyReport(checks=checks)
