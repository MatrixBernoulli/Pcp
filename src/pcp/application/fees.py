"""Cálculo de tarifas (pricing del iniciador de pagos).

Modelo de cobro típico de un PSP/iniciador en Chile: un componente porcentual
sobre el monto más un fijo por transacción. PCP cobra notablemente menos que la
adquirencia tradicional de tarjetas porque el TEF no paga tasa de intercambio.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from pcp.domain.money import Money
from pcp.domain.payment import FeeBreakdown


@dataclass(frozen=True)
class FeePlan:
    """Plan tarifario. ``rate`` es fracción (0.0089 = 0.89%)."""

    name: str
    rate: Decimal
    fixed: Money
    min_fee: Money

    def quote(self, gross: Money) -> FeeBreakdown:
        variable = gross.apply_rate(self.rate)
        fee = variable + self.fixed
        if fee.amount < self.min_fee.amount:
            fee = self.min_fee
        # La comisión nunca puede exceder el bruto.
        if fee.amount > gross.amount:
            fee = gross
        net = gross - fee
        return FeeBreakdown(gross=gross, fee=fee, net=net)


# Catálogo de planes. Las tarifas son ilustrativas y configurables por comercio.
PLANS: dict[str, FeePlan] = {
    "standard": FeePlan(
        name="standard",
        rate=Decimal("0.0089"),          # 0,89%
        fixed=Money.clp(0),
        min_fee=Money.clp(60),
    ),
    "pyme": FeePlan(
        name="pyme",
        rate=Decimal("0.0069"),          # 0,69% para alto volumen PYME
        fixed=Money.clp(0),
        min_fee=Money.clp(45),
    ),
    "flat": FeePlan(
        name="flat",
        rate=Decimal("0"),
        fixed=Money.clp(120),            # tarifa plana por transacción
        min_fee=Money.clp(120),
    ),
}


def get_plan(name: str) -> FeePlan:
    return PLANS.get(name, PLANS["standard"])
