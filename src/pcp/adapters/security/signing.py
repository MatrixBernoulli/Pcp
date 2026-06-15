"""Firma HMAC-SHA256 para webhooks salientes.

Los comercios verifican que las notificaciones de pago provienen realmente de
PCP comprobando esta firma. Es el mismo patrón que usan Stripe, Khipu o
Transbank para sus webhooks.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time


def sign_payload(secret: str, payload: dict, *, timestamp: int | None = None) -> str:
    """Devuelve una cabecera de firma ``t=<ts>,v1=<hmac>``."""
    ts = timestamp if timestamp is not None else int(time.time())
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    message = f"{ts}.{body}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return f"t={ts},v1={digest}"


def verify_signature(
    secret: str,
    payload: dict,
    header: str,
    *,
    tolerance_seconds: int = 300,
    now: int | None = None,
) -> bool:
    """Verifica la firma y la ventana temporal (anti-replay)."""
    try:
        parts = dict(p.split("=", 1) for p in header.split(","))
        ts = int(parts["t"])
        received = parts["v1"]
    except (ValueError, KeyError):
        return False

    current = now if now is not None else int(time.time())
    if abs(current - ts) > tolerance_seconds:
        return False

    expected = sign_payload(secret, payload, timestamp=ts).split("v1=")[1]
    return hmac.compare_digest(expected, received)
