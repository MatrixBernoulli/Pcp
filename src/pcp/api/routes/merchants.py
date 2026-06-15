"""Endpoints de comercios."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from pcp.api.deps import get_container
from pcp.api.schemas import MerchantIn, MerchantOut
from pcp.container import Container
from pcp.domain.account import Merchant
from pcp.domain.errors import DomainError
from pcp.domain.rut import Rut

router = APIRouter(prefix="/v1/merchants", tags=["merchants"])


@router.post("", response_model=MerchantOut, status_code=201)
def create_merchant(body: MerchantIn, c: Container = Depends(get_container)) -> MerchantOut:
    try:
        merchant = Merchant(
            legal_name=body.legal_name,
            rut=Rut.parse(body.rut),
            payout_account=body.payout_account.to_domain(),
            fee_plan=body.fee_plan,
        )
    except DomainError as e:
        raise HTTPException(status_code=422, detail={"error": str(e), "code": e.code})
    c.merchants.add(merchant)
    # El comercio debe poder recibir abonos en la red.
    c.bank.open_account(merchant.payout_account, initial_balance=0)
    return MerchantOut.of(merchant)


@router.get("/{merchant_id}", response_model=MerchantOut)
def get_merchant(merchant_id: str, c: Container = Depends(get_container)) -> MerchantOut:
    merchant = c.merchants.get(merchant_id)
    if merchant is None:
        raise HTTPException(status_code=404, detail={"error": "no encontrado", "code": "not_found"})
    return MerchantOut.of(merchant)


@router.get("", response_model=list[MerchantOut])
def list_merchants(c: Container = Depends(get_container)) -> list[MerchantOut]:
    return [MerchantOut.of(m) for m in c.merchants.list()]
