"""Endpoints de consentimientos (autorización del pagador)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from pcp.api.deps import get_container
from pcp.api.schemas import ConsentIn, ConsentOut
from pcp.container import Container
from pcp.domain.errors import DomainError
from pcp.domain.money import Money

router = APIRouter(prefix="/v1/consents", tags=["consents"])


@router.post("", response_model=ConsentOut, status_code=201)
def create_consent(body: ConsentIn, c: Container = Depends(get_container)) -> ConsentOut:
    try:
        consent = c.consent_service.create(
            merchant_id=body.merchant_id,
            amount=Money.clp(body.amount_clp),
            debtor_account=body.debtor_account.to_domain(),
            reference=body.reference,
        )
    except DomainError as e:
        raise HTTPException(status_code=422, detail={"error": str(e), "code": e.code})
    return ConsentOut.of(consent)


@router.post("/{consent_id}/authorise", response_model=ConsentOut)
def authorise_consent(consent_id: str, c: Container = Depends(get_container)) -> ConsentOut:
    try:
        consent = c.consent_service.authorise(consent_id)
    except DomainError as e:
        raise HTTPException(status_code=409, detail={"error": str(e), "code": e.code})
    return ConsentOut.of(consent)


@router.post("/{consent_id}/revoke", response_model=ConsentOut)
def revoke_consent(consent_id: str, c: Container = Depends(get_container)) -> ConsentOut:
    try:
        consent = c.consent_service.revoke(consent_id)
    except DomainError as e:
        raise HTTPException(status_code=409, detail={"error": str(e), "code": e.code})
    return ConsentOut.of(consent)


@router.get("/{consent_id}", response_model=ConsentOut)
def get_consent(consent_id: str, c: Container = Depends(get_container)) -> ConsentOut:
    consent = c.consents.get(consent_id)
    if consent is None:
        raise HTTPException(status_code=404, detail={"error": "no encontrado", "code": "not_found"})
    return ConsentOut.of(consent)
