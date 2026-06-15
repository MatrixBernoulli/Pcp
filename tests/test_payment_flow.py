"""Pruebas del flujo de iniciación de pago de extremo a extremo."""

import pytest

from pcp.adapters.bank.simulated_bank import BankSimConfig, SimulatedBankingNetwork
from pcp.domain.enums import ConsentStatus, PaymentStatus
from pcp.domain.errors import ConsentNotAuthorised, InsufficientFunds  # noqa: F401
from pcp.domain.money import Money


def test_pago_liquidado(container, merchant, payer_account):
    consent = container.consent_service.create(
        merchant_id=merchant.id,
        amount=Money.clp(19_990),
        debtor_account=payer_account,
        reference="Compra",
    )
    container.consent_service.authorise(consent.id)
    payment = container.payment_service.initiate(consent_id=consent.id, idempotency_key="k1")

    assert payment.status == PaymentStatus.SETTLED
    assert payment.fees.gross == Money.clp(19_990)
    assert payment.fees.net + payment.fees.fee == payment.fees.gross
    # El consentimiento quedó consumido.
    assert container.consents.get(consent.id).status == ConsentStatus.CONSUMED


def test_no_inicia_sin_autorizar(container, merchant, payer_account):
    consent = container.consent_service.create(
        merchant_id=merchant.id,
        amount=Money.clp(5_000),
        debtor_account=payer_account,
        reference="x",
    )
    with pytest.raises(ConsentNotAuthorised):
        container.payment_service.initiate(consent_id=consent.id, idempotency_key="k2")


def test_fondos_insuficientes_rechaza(container, merchant):
    from pcp.domain.account import AccountType, BankAccount
    from pcp.domain.rut import Rut, compute_dv

    pobre = BankAccount(
        bank_code="012",
        account_number="333",
        account_type=AccountType.CUENTA_RUT,
        holder_rut=Rut(9_000_000, compute_dv(9_000_000)),
        holder_name="Sin saldo",
    )
    container.bank.open_account(pobre, initial_balance=100)
    consent = container.consent_service.create(
        merchant_id=merchant.id,
        amount=Money.clp(50_000),
        debtor_account=pobre,
        reference="x",
    )
    container.consent_service.authorise(consent.id)
    payment = container.payment_service.initiate(consent_id=consent.id, idempotency_key="k3")

    assert payment.status == PaymentStatus.REJECTED
    assert "insuficientes" in (payment.failure_reason or "")
    # Sin asiento en el ledger.
    assert container.ledger.settlement_count == 0


def test_fallo_tecnico_no_asienta(container, merchant, payer_account):
    # Forzamos 100% de fallo técnico.
    container.bank.config = BankSimConfig(tech_failure_rate=1.0)
    consent = container.consent_service.create(
        merchant_id=merchant.id,
        amount=Money.clp(10_000),
        debtor_account=payer_account,
        reference="x",
    )
    container.consent_service.authorise(consent.id)
    payment = container.payment_service.initiate(consent_id=consent.id, idempotency_key="k4")

    assert payment.status == PaymentStatus.FAILED
    assert container.ledger.settlement_count == 0
