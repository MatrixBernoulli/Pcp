"""Contenedor de composición (composition root).

Construye y cablea todas las dependencias concretas. Es el único lugar donde la
infraestructura se conecta con la aplicación; el resto del código depende solo de
puertos. Cambiar de banco simulado a banco real, o de memoria a PostgreSQL, se
hace exclusivamente aquí.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from pcp.adapters.bank.simulated_bank import BankSimConfig, SimulatedBankingNetwork
from pcp.adapters.clock import SystemClock
from pcp.adapters.ledger.double_entry import DoubleEntryLedger
from pcp.adapters.repositories.memory import (
    InMemoryConsentRepository,
    InMemoryMerchantRepository,
    InMemoryPaymentRepository,
)
from pcp.application.consent_service import ConsentService
from pcp.application.payment_service import PaymentService
from pcp.config import Settings, settings as default_settings
from pcp.domain.account import AccountType, BankAccount
from pcp.domain.rut import Rut


@dataclass
class Container:
    settings: Settings
    merchants: InMemoryMerchantRepository
    consents: InMemoryConsentRepository
    payments: InMemoryPaymentRepository
    bank: SimulatedBankingNetwork
    ledger: DoubleEntryLedger
    consent_service: ConsentService
    payment_service: PaymentService
    fee_account: BankAccount
    clock: SystemClock


def build_container(
    settings: Settings | None = None,
    *,
    seed: int = 1234,
    sim_config: BankSimConfig | None = None,
) -> Container:
    cfg = settings or default_settings

    merchants = InMemoryMerchantRepository()
    consents = InMemoryConsentRepository()
    payments = InMemoryPaymentRepository()
    ledger = DoubleEntryLedger()
    clock = SystemClock()

    bank = SimulatedBankingNetwork(
        config=sim_config
        or BankSimConfig(
            reject_rate=cfg.sim_reject_rate,
            tech_failure_rate=cfg.sim_tech_failure_rate,
        ),
        rng=random.Random(seed),
    )

    fee_account = BankAccount(
        bank_code=cfg.fee_bank_code,
        account_number=cfg.fee_account_number,
        account_type=AccountType.CUENTA_CORRIENTE,
        holder_rut=Rut.parse(cfg.fee_holder_rut),
        holder_name="PCP SpA — Recaudación",
    )
    bank.open_account(fee_account, initial_balance=0)

    consent_service = ConsentService(consents=consents, merchants=merchants)
    payment_service = PaymentService(
        payments=payments,
        consents=consents,
        merchants=merchants,
        bank=bank,
        ledger=ledger,
        fee_collection_account=fee_account,
    )

    return Container(
        settings=cfg,
        merchants=merchants,
        consents=consents,
        payments=payments,
        bank=bank,
        ledger=ledger,
        consent_service=consent_service,
        payment_service=payment_service,
        fee_account=fee_account,
        clock=clock,
    )
