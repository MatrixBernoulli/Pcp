"""Endpoints de pagos (iniciación del TEF)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException

from pcp.api.deps import get_container
from pcp.api.schemas import PaymentIn, PaymentOut
from pcp.container import Container
from pcp.domain.errors import DomainError

router = APIRouter(prefix="/v1/payments", tags=["payments"])


@router.post("", response_model=PaymentOut, status_code=201)
def initiate_payment(
    body: PaymentIn,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    c: Container = Depends(get_container),
) -> PaymentOut:
    try:
        payment = c.payment_service.initiate(
            consent_id=body.consent_id, idempotency_key=idempotency_key
        )
    except DomainError as e:
        raise HTTPException(status_code=409, detail={"error": str(e), "code": e.code})
    return PaymentOut.of(payment)


@router.get("/{payment_id}", response_model=PaymentOut)
def get_payment(payment_id: str, c: Container = Depends(get_container)) -> PaymentOut:
    payment = c.payments.get(payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail={"error": "no encontrado", "code": "not_found"})
    return PaymentOut.of(payment)


@router.get("", response_model=list[PaymentOut])
def list_payments(c: Container = Depends(get_container)) -> list[PaymentOut]:
    return [PaymentOut.of(p) for p in c.payments.list()]
