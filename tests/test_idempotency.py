"""Pruebas de idempotencia en la iniciación de pagos."""

import pytest

from pcp.domain.errors import DuplicateIdempotencyKey
from pcp.domain.money import Money


def test_replay_devuelve_mismo_pago(container, merchant, payer_account):
    consent = container.consent_service.create(
        merchant_id=merchant.id,
        amount=Money.clp(12_345),
        debtor_account=payer_account,
        reference="x",
    )
    container.consent_service.authorise(consent.id)

    p1 = container.payment_service.initiate(consent_id=consent.id, idempotency_key="same")
    p2 = container.payment_service.initiate(consent_id=consent.id, idempotency_key="same")

    assert p1.id == p2.id
    # Un solo asiento contable pese a dos llamadas.
    assert container.ledger.settlement_count == 1


def test_misma_clave_distinto_consentimiento_falla(container, merchant, payer_account):
    c1 = container.consent_service.create(
        merchant_id=merchant.id, amount=Money.clp(1_000),
        debtor_account=payer_account, reference="a",
    )
    c2 = container.consent_service.create(
        merchant_id=merchant.id, amount=Money.clp(2_000),
        debtor_account=payer_account, reference="b",
    )
    container.consent_service.authorise(c1.id)
    container.consent_service.authorise(c2.id)

    container.payment_service.initiate(consent_id=c1.id, idempotency_key="dup")
    with pytest.raises(DuplicateIdempotencyKey):
        container.payment_service.initiate(consent_id=c2.id, idempotency_key="dup")
