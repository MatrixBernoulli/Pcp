"""Validación y normalización del RUT/RUN chileno.

El RUT (Rol Único Tributario) usa un dígito verificador calculado con el
algoritmo de módulo 11. Esta implementación valida, normaliza y formatea RUTs,
y es usada tanto por personas (RUN) como por empresas.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .errors import InvalidRut

_CLEAN_RE = re.compile(r"[^0-9kK]")


def compute_dv(number: int) -> str:
    """Calcula el dígito verificador (módulo 11) para el cuerpo numérico."""
    reversed_digits = [int(d) for d in reversed(str(number))]
    factors = [2, 3, 4, 5, 6, 7]
    total = sum(d * factors[i % 6] for i, d in enumerate(reversed_digits))
    remainder = 11 - (total % 11)
    if remainder == 11:
        return "0"
    if remainder == 10:
        return "K"
    return str(remainder)


@dataclass(frozen=True)
class Rut:
    """RUT validado. ``number`` es el cuerpo y ``dv`` el dígito verificador."""

    number: int
    dv: str

    @classmethod
    def parse(cls, raw: str) -> "Rut":
        if raw is None:
            raise InvalidRut("RUT vacío.")
        cleaned = _CLEAN_RE.sub("", str(raw)).upper()
        if len(cleaned) < 2:
            raise InvalidRut(f"RUT demasiado corto: {raw!r}")
        body, dv = cleaned[:-1], cleaned[-1]
        if not body.isdigit():
            raise InvalidRut(f"Cuerpo de RUT inválido: {raw!r}")
        number = int(body)
        expected = compute_dv(number)
        if dv != expected:
            raise InvalidRut(
                f"Dígito verificador inválido para {raw!r}: esperado {expected}, recibido {dv}"
            )
        return cls(number=number, dv=dv)

    @classmethod
    def is_valid(cls, raw: str) -> bool:
        try:
            cls.parse(raw)
            return True
        except InvalidRut:
            return False

    def format(self, dots: bool = True) -> str:
        """Devuelve el RUT formateado, p. ej. ``12.345.678-5``."""
        body = str(self.number)
        if dots:
            body = f"{self.number:,}".replace(",", ".")
        return f"{body}-{self.dv}"

    @property
    def normalized(self) -> str:
        """Forma canónica sin puntos: ``12345678-5``."""
        return f"{self.number}-{self.dv}"

    def __str__(self) -> str:  # pragma: no cover - cosmético
        return self.format()
