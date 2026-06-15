"""Pruebas de los objetos de valor monetarios."""

from decimal import Decimal

import pytest

from pcp.domain.errors import CurrencyMismatch, InvalidAmount
from pcp.domain.money import UF, Money, UFConverter


def test_suma_y_resta():
    assert Money.clp(1000) + Money.clp(500) == Money.clp(1500)
    assert Money.clp(1000) - Money.clp(500) == Money.clp(500)


def test_formato_chileno():
    assert Money.clp(1_234_567).format() == "$1.234.567"
    assert Money.clp(-2_000).format() == "-$2.000"


def test_apply_rate_redondea():
    # 0,89% de 19.990 = 177,911 -> 178
    assert Money.clp(19_990).apply_rate(Decimal("0.0089")) == Money.clp(178)


def test_no_mezcla_monedas():
    with pytest.raises(CurrencyMismatch):
        Money(1000, "USD")


def test_monto_debe_ser_entero():
    with pytest.raises(InvalidAmount):
        Money(10.5)  # type: ignore[arg-type]


def test_uf_a_clp():
    conv = UFConverter(clp_per_uf=Decimal("39250"))
    assert conv.to_clp(UF(Decimal("1000"))) == Money.clp(39_250_000)


def test_capital_1000_uf():
    # El capital semilla de la startup: 1.000 UF.
    conv = UFConverter(clp_per_uf=Decimal("39250"))
    capital = conv.to_clp(UF(Decimal("1000")))
    assert capital.amount == 39_250_000
