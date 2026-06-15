"""PCP — Plataforma de Cobros y Pagos.

Iniciador de Pagos (PISP) para Chile, construido sobre el marco de la
Ley Fintech 21.521 y el Sistema de Finanzas Abiertas (SFA / Open Finance).

La arquitectura sigue un estilo hexagonal (puertos y adaptadores):

    domain/        -> núcleo de negocio, sin dependencias externas
    application/   -> casos de uso y puertos (interfaces)
    adapters/      -> implementaciones de infraestructura (banca, ledger, repos)
    api/           -> capa de exposición HTTP (FastAPI)
    simulation/    -> motor de simulación y verificación de invariantes
"""

__version__ = "0.1.0"
__all__ = ["__version__"]
