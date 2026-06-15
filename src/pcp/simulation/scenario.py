"""Generador de escenarios: crea comercios y pagadores y ejecuta operaciones.

Su objetivo no es solo "que funcione", sino estresar la infraestructura con
miles de operaciones (incluyendo fallos y reintentos idempotentes) y luego
verificar que todos los invariantes de consistencia siguen cumpliéndose.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from pcp.adapters.bank.simulated_bank import BANK_CODES, BankSimConfig
from pcp.container import Container, build_container
from pcp.domain.account import AccountType, BankAccount, Merchant
from pcp.domain.enums import PaymentStatus
from pcp.domain.errors import DomainError
from pcp.domain.identifiers import new_id
from pcp.domain.money import Money
from pcp.domain.rut import Rut, compute_dv

from .consistency import ConsistencyReport, run_consistency_checks

_BANK_CODES = [c for c in BANK_CODES if c != "672"]
_FEE_PLANS = ["standard", "pyme", "flat"]


def _random_rut(rng: random.Random) -> Rut:
    body = rng.randint(1_000_000, 25_000_000)
    return Rut(number=body, dv=compute_dv(body))


def _random_account(rng: random.Random, name: str) -> BankAccount:
    return BankAccount(
        bank_code=rng.choice(_BANK_CODES),
        account_number=str(rng.randint(10_000_000, 99_999_999)),
        account_type=rng.choice(list(AccountType)),
        holder_rut=_random_rut(rng),
        holder_name=name,
    )


@dataclass
class SimulationResult:
    operations: int
    settled: int
    failed: int
    rejected: int
    idempotent_replays: int
    gross_volume: int
    fee_revenue: int
    consistency: ConsistencyReport
    container: Container = field(repr=False)

    @property
    def ok(self) -> bool:
        return self.consistency.ok

    def summary(self) -> str:
        avg = self.gross_volume / self.settled if self.settled else 0
        lines = [
            "═" * 62,
            " RESULTADO DE LA SIMULACIÓN — PCP Iniciador de Pagos",
            "═" * 62,
            f" Operaciones generadas : {self.operations:,}",
            f" Liquidadas (SETTLED)  : {self.settled:,}",
            f" Fallidas (FAILED)     : {self.failed:,}",
            f" Rechazadas (REJECTED) : {self.rejected:,}",
            f" Reintentos idempotentes: {self.idempotent_replays:,}",
            f" Volumen bruto         : ${self.gross_volume:,.0f} CLP",
            f" Ticket promedio       : ${avg:,.0f} CLP",
            f" Ingresos por comisión : ${self.fee_revenue:,.0f} CLP",
            "─" * 62,
            str(self.consistency),
            "═" * 62,
        ]
        return "\n".join(lines)


def run_simulation(
    *,
    n_operations: int = 1000,
    n_merchants: int = 8,
    seed: int = 2026,
    reject_rate: float = 0.03,
    tech_failure_rate: float = 0.02,
    replay_rate: float = 0.05,
    min_amount: int = 1_000,
    max_amount: int = 850_000,
) -> SimulationResult:
    rng = random.Random(seed)
    container = build_container(
        seed=seed,
        sim_config=BankSimConfig(reject_rate=reject_rate, tech_failure_rate=tech_failure_rate),
    )

    # 1) Crear comercios con su cuenta de abono.
    merchants: list[Merchant] = []
    for i in range(n_merchants):
        acct = _random_account(rng, f"Comercio {i + 1} SpA")
        container.bank.open_account(acct, initial_balance=0)
        merchant = Merchant(
            legal_name=f"Comercio {i + 1} SpA",
            rut=_random_rut(rng),
            payout_account=acct,
            fee_plan=rng.choice(_FEE_PLANS),
        )
        container.merchants.add(merchant)
        merchants.append(merchant)

    # 2) Crear un pool de pagadores con saldo suficiente.
    payers: list[BankAccount] = []
    for i in range(max(20, n_operations // 10)):
        acct = _random_account(rng, f"Pagador {i + 1}")
        # Saldo holgado para cubrir varios pagos.
        container.bank.open_account(acct, initial_balance=max_amount * 6)
        payers.append(acct)

    # El total de la red queda fijado tras el fondeo inicial.
    initial_bank_total = container.bank.total_balance()

    # 3) Ejecutar operaciones.
    settled = failed = rejected = replays = 0
    gross_volume = 0

    for _ in range(n_operations):
        merchant = rng.choice(merchants)
        payer = rng.choice(payers)
        amount = Money.clp(rng.randint(min_amount, max_amount))
        idem_key = new_id("idem")

        try:
            consent = container.consent_service.create(
                merchant_id=merchant.id,
                amount=amount,
                debtor_account=payer,
                reference=f"Cobro {merchant.legal_name}",
            )
            container.consent_service.authorise(consent.id)
            payment = container.payment_service.initiate(
                consent_id=consent.id, idempotency_key=idem_key
            )
        except DomainError:
            # Una excepción de dominio (p. ej. consentimiento inválido) no debe
            # romper la consistencia: simplemente no produce movimiento.
            continue

        if payment.status == PaymentStatus.SETTLED:
            settled += 1
            gross_volume += payment.fees.gross.amount
            # Reintento idempotente ocasional: debe devolver el MISMO pago.
            if rng.random() < replay_rate:
                replay = container.payment_service.initiate(
                    consent_id=consent.id, idempotency_key=idem_key
                )
                assert replay.id == payment.id, "¡La idempotencia falló!"
                replays += 1
        elif payment.status == PaymentStatus.FAILED:
            failed += 1
        elif payment.status == PaymentStatus.REJECTED:
            rejected += 1

    report = run_consistency_checks(container, initial_bank_total=initial_bank_total)

    return SimulationResult(
        operations=n_operations,
        settled=settled,
        failed=failed,
        rejected=rejected,
        idempotent_replays=replays,
        gross_volume=gross_volume,
        fee_revenue=container.ledger.total_revenue(),
        consistency=report,
        container=container,
    )
