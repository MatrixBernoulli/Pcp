"""Generación de identificadores legibles y trazables.

Los IDs llevan un prefijo por tipo de entidad para facilitar el debugging y la
trazabilidad en logs y conciliaciones (estilo Stripe: ``pay_...``).
"""

from __future__ import annotations

import secrets

_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz"


def _token(length: int = 20) -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(length))


def new_id(prefix: str) -> str:
    return f"{prefix}_{_token()}"


def merchant_id() -> str:
    return new_id("mer")


def consent_id() -> str:
    return new_id("con")


def payment_id() -> str:
    return new_id("pay")


def transfer_id() -> str:
    return new_id("tef")


def journal_id() -> str:
    return new_id("jnl")
