"""Objetos de valor monetarios para Chile: CLP y UF.

Decisiones de modelado
----------------------
* El peso chileno (CLP) **no usa decimales** en la práctica operativa, por lo
  que ``Money`` almacena montos como enteros de pesos. Esto elimina por
  completo los errores de redondeo con punto flotante.
* La UF (Unidad de Fomento) es una unidad reajustable cuyo valor en pesos
  cambia a diario. Se modela aparte (``UF`` + ``UFConverter``) porque su
  conversión a CLP depende de un valor externo publicado por el Banco Central.
* Todas las operaciones aritméticas validan que la moneda coincida; mezclar
  monedas lanza ``CurrencyMismatch`` en lugar de producir resultados erróneos.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .errors import CurrencyMismatch, InvalidAmount

CLP = "CLP"


@dataclass(frozen=True, order=True)
class Money:
    """Monto en pesos chilenos enteros.

    Es inmutable y comparable. ``amount`` está expresado en pesos (la unidad
    mínima operativa del CLP).
    """

    amount: int
    currency: str = CLP

    def __post_init__(self) -> None:
        if not isinstance(self.amount, int) or isinstance(self.amount, bool):
            raise InvalidAmount("El monto debe ser un entero de pesos (CLP).")
        if self.currency != CLP:
            raise CurrencyMismatch(f"Moneda no soportada por Money: {self.currency!r}")

    # -- Constructores ----------------------------------------------------
    @classmethod
    def clp(cls, pesos: int) -> "Money":
        return cls(int(pesos), CLP)

    @classmethod
    def zero(cls) -> "Money":
        return cls(0, CLP)

    # -- Aritmética -------------------------------------------------------
    def _check(self, other: "Money") -> None:
        if not isinstance(other, Money):
            raise InvalidAmount("Solo se puede operar Money con Money.")
        if other.currency != self.currency:
            raise CurrencyMismatch(
                f"No se pueden mezclar monedas: {self.currency} y {other.currency}"
            )

    def __add__(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, factor: int) -> "Money":
        if not isinstance(factor, int) or isinstance(factor, bool):
            raise InvalidAmount("Solo se puede multiplicar Money por un entero.")
        return Money(self.amount * factor, self.currency)

    def apply_rate(self, rate: Decimal) -> "Money":
        """Aplica una tasa decimal (p. ej. una comisión) redondeando a pesos."""
        if not isinstance(rate, Decimal):
            rate = Decimal(str(rate))
        result = (Decimal(self.amount) * rate).quantize(Decimal("1"), ROUND_HALF_UP)
        return Money(int(result), self.currency)

    # -- Predicados -------------------------------------------------------
    @property
    def is_zero(self) -> bool:
        return self.amount == 0

    @property
    def is_positive(self) -> bool:
        return self.amount > 0

    # -- Representación ---------------------------------------------------
    def format(self) -> str:
        """Formato chileno: separador de miles con punto, p. ej. ``$1.234.567``."""
        sign = "-" if self.amount < 0 else ""
        return f"{sign}${abs(self.amount):,.0f}".replace(",", ".")

    def __str__(self) -> str:  # pragma: no cover - cosmético
        return f"{self.format()} {self.currency}"


@dataclass(frozen=True, order=True)
class UF:
    """Cantidad expresada en Unidades de Fomento.

    Se almacena como ``Decimal`` con hasta 4 decimales (precisión habitual en
    contratos chilenos).
    """

    value: Decimal

    def __post_init__(self) -> None:
        # Normaliza a Decimal de 4 decimales.
        object.__setattr__(self, "value", Decimal(str(self.value)).quantize(Decimal("0.0001")))
        if self.value < 0:
            raise InvalidAmount("La cantidad de UF no puede ser negativa.")

    def __str__(self) -> str:  # pragma: no cover - cosmético
        return f"UF {self.value}"


@dataclass(frozen=True)
class UFConverter:
    """Convierte UF a CLP usando el valor diario de la UF.

    ``clp_per_uf`` es el valor de 1 UF en pesos (publicado por el Banco Central
    de Chile). En producción provendría de un servicio externo; aquí se inyecta
    para mantener el dominio puro y testeable.
    """

    clp_per_uf: Decimal

    def to_clp(self, uf: UF) -> Money:
        if not isinstance(self.clp_per_uf, Decimal):
            object.__setattr__(self, "clp_per_uf", Decimal(str(self.clp_per_uf)))
        pesos = (uf.value * self.clp_per_uf).quantize(Decimal("1"), ROUND_HALF_UP)
        return Money(int(pesos), CLP)
