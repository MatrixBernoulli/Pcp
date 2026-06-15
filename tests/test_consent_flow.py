"""Pruebas de la máquina de estados del consentimiento."""

from datetime import datetime, timedelta, timezone

import pytest

from pcp.domain.account import AccountType, BankAccount
from pcp.domain.consent import Consent
from pcp.domain.enums import ConsentStatus
from pcp.domain.errors import ConsentExpired, InvalidStateTransition
from pcp.domain.money import Money
from pcp.domain.rut import Rut, compute_dv


def _account() -> BankAccount:
    return BankAccount(
        bank_code="012",
        account_number="999",
        account_type=AccountType.CUENTA_VISTA,
        holder_rut=Rut(10_000_000, compute_dv(10_000_000)),
        holder_name="Test",
    )


def _consent() -> Consent:
    return Consent(
        merchant_id="mer_x",
        amount=Money.clp(10_000),
        debtor_account=_account(),
        reference="test",
    )


def test_flujo_feliz():
    c = _consent()
    assert c.status == ConsentStatus.AWAITING_AUTHORISATION
    c.authorise()
    assert c.status == ConsentStatus.AUTHORISED
    c.consume()
    assert c.status == ConsentStatus.CONSUMED


def test_no_se_puede_consumir_sin_autorizar():
    c = _consent()
    with pytest.raises(InvalidStateTransition):
        c.consume()


def test_no_reusar_consentimiento_consumido():
    c = _consent()
    c.authorise()
    c.consume()
    with pytest.raises(InvalidStateTransition):
        c.consume()


def test_expiracion():
    c = _consent()
    c.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    with pytest.raises(ConsentExpired):
        c.authorise()
    assert c.status == ConsentStatus.EXPIRED
