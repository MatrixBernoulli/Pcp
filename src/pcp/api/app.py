"""Punto de entrada de la API FastAPI.

Arranque:
    uvicorn pcp.api.app:app --reload   (con PYTHONPATH=src)
o bien:
    make api
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from pcp import __version__
from pcp.api.deps import get_container
from pcp.api.routes import consents, merchants, payments, system


@asynccontextmanager
async def lifespan(app: FastAPI):  # pragma: no cover
    get_container()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="PCP — Iniciador de Pagos (Chile)",
        version=__version__,
        description=(
            "API de iniciación de pagos vía TEF bajo el marco de la Ley Fintech "
            "21.521 y el Sistema de Finanzas Abiertas (SFA). Flujo: "
            "consentimiento → autorización → iniciación → liquidación."
        ),
        lifespan=lifespan,
    )

    app.include_router(system.router)
    app.include_router(merchants.router)
    app.include_router(consents.router)
    app.include_router(payments.router)

    return app


app = create_app()
