"""Configuración de pruebas: agrega ``src`` al path e inyecta fixtures."""

from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pcp.adapters.bank.simulated_bank import BankSimConfig  # noqa: E402
from pcp.container import build_container  # noqa: E402
from pcp.domain.account import AccountType, BankAccount, Merchant  # noqa: E402
from pcp.domain.rut import Rut, compute_dv  # noqa: E402


def valid_rut(body: int) -> Rut:
    return Rut(number=body, dv=compute_dv(body))


@pytest.fixture
def container():
    return build_container(seed=99, sim_config=BankSimConfig())


@pytest.fixture
def payer_account(container):
    acct = BankAccount(
        bank_code="012",
        account_number="11111111",
        account_type=AccountType.CUENTA_RUT,
        holder_rut=valid_rut(15_111_222),
        holder_name="Juan Pagador",
    )
    container.bank.open_account(acct, initial_balance=5_000_000)
    return acct


@pytest.fixture
def merchant(container):
    acct = BankAccount(
        bank_code="037",
        account_number="22222222",
        account_type=AccountType.CUENTA_CORRIENTE,
        holder_rut=valid_rut(76_222_333),
        holder_name="Tienda Demo SpA",
    )
    container.bank.open_account(acct, initial_balance=0)
    m = Merchant(
        legal_name="Tienda Demo SpA",
        rut=valid_rut(76_222_333),
        payout_account=acct,
        fee_plan="standard",
    )
    container.merchants.add(m)
    return m
