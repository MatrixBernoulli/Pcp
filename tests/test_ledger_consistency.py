"""Pruebas del ledger de partida doble y los invariantes de consistencia."""

import pytest

from pcp.adapters.ledger.double_entry import (
    DoubleEntryLedger,
    JournalEntry,
    LedgerLine,
    UnbalancedEntry,
)


def test_asiento_descuadrado_se_rechaza():
    with pytest.raises(UnbalancedEntry):
        JournalEntry(
            payment_id="pay_1",
            lines=(LedgerLine("a", 100), LedgerLine("b", -90)),
        )


def test_asiento_balanceado_ok():
    entry = JournalEntry(
        payment_id="pay_1",
        lines=(LedgerLine("a", 100), LedgerLine("b", -100)),
    )
    ledger = DoubleEntryLedger()
    ledger.post(entry)
    assert ledger.is_balanced()
    assert ledger.balance("a") == 100
    assert ledger.balance("b") == -100


def test_revenue_positivo():
    ledger = DoubleEntryLedger()
    ledger.post(
        JournalEntry(
            payment_id="pay_2",
            lines=(
                LedgerLine("clearing:x", 1000),
                LedgerLine("payout:m", -900),
                LedgerLine(DoubleEntryLedger.REVENUE_ACCOUNT, -100),
            ),
        )
    )
    assert ledger.total_revenue() == 100
    assert ledger.is_balanced()
