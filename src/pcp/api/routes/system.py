"""Endpoints de sistema: salud, ledger y utilidades de simulación (dev)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from pcp.api.deps import get_container
from pcp.api.schemas import SimAccountIn
from pcp.container import Container
from pcp.domain.errors import DomainError

router = APIRouter(tags=["system"])


@router.get("/health")
def health(c: Container = Depends(get_container)) -> dict:
    return {
        "status": "ok",
        "app": c.settings.app_name,
        "environment": c.settings.environment,
        "ledger_balanced": c.ledger.is_balanced(),
    }


@router.get("/v1/ledger/trial-balance")
def trial_balance(c: Container = Depends(get_container)) -> dict:
    tb = c.ledger.trial_balance()
    return {
        "balanced": c.ledger.is_balanced(),
        "global_sum": c.ledger.global_sum(),
        "revenue_clp": c.ledger.total_revenue(),
        "settlements": c.ledger.settlement_count,
        "accounts": tb,
    }


@router.post("/v1/_sim/accounts", status_code=201)
def sim_open_account(body: SimAccountIn, c: Container = Depends(get_container)) -> dict:
    """Abre/fondea una cuenta en la red bancaria simulada (solo desarrollo)."""
    if c.settings.environment == "production":
        raise HTTPException(status_code=403, detail={"error": "deshabilitado en prod", "code": "forbidden"})
    try:
        account = body.account.to_domain()
    except DomainError as e:
        raise HTTPException(status_code=422, detail={"error": str(e), "code": e.code})
    c.bank.open_account(account, initial_balance=body.initial_balance_clp)
    return {"account": account.key, "balance_clp": c.bank.balance(account)}
