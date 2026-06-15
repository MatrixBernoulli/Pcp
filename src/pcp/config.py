"""Configuración de la aplicación.

Se lee de variables de entorno con valores por defecto razonables para
desarrollo. En producción, ``WEBHOOK_SECRET`` y las credenciales de banco deben
provenir de un gestor de secretos.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Settings:
    app_name: str = "PCP — Iniciador de Pagos"
    environment: str = os.getenv("PCP_ENV", "development")
    webhook_secret: str = os.getenv("PCP_WEBHOOK_SECRET", "dev-secret-no-usar-en-prod")

    # Cuenta de recaudación de comisiones de PCP (en la red bancaria).
    fee_bank_code: str = os.getenv("PCP_FEE_BANK_CODE", "012")
    fee_account_number: str = os.getenv("PCP_FEE_ACCOUNT", "9000000001")
    fee_holder_rut: str = os.getenv("PCP_FEE_RUT", "77777777-7")

    # Valor de la UF en CLP (en producción se obtiene del Banco Central).
    uf_clp: Decimal = Decimal(os.getenv("PCP_UF_CLP", "39250"))

    # Parámetros de simulación de la red bancaria.
    sim_reject_rate: float = float(os.getenv("PCP_SIM_REJECT_RATE", "0.0"))
    sim_tech_failure_rate: float = float(os.getenv("PCP_SIM_TECH_FAIL_RATE", "0.0"))


settings = Settings()
