"""Caso de uso: gestión del ciclo de vida del consentimiento."""

from __future__ import annotations

from datetime import datetime, timezone

from pcp.domain.account import BankAccount
from pcp.domain.consent import Consent
from pcp.domain.errors import ValidationError
from pcp.domain.money import Money

from .ports import ConsentRepository, MerchantRepository


class ConsentService:
    def __init__(self, consents: ConsentRepository, merchants: MerchantRepository) -> None:
        self._consents = consents
        self._merchants = merchants

    def create(
        self,
        *,
        merchant_id: str,
        amount: Money,
        debtor_account: BankAccount,
        reference: str,
    ) -> Consent:
        merchant = self._merchants.get(merchant_id)
        if merchant is None:
            raise ValidationError(f"Comercio inexistente: {merchant_id}")
        if not merchant.active:
            raise ValidationError(f"Comercio inactivo: {merchant_id}")
        if not amount.is_positive:
            raise ValidationError("El monto del consentimiento debe ser positivo.")
        consent = Consent(
            merchant_id=merchant_id,
            amount=amount,
            debtor_account=debtor_account,
            reference=reference,
        )
        self._consents.add(consent)
        return consent

    def authorise(self, consent_id: str, *, now: datetime | None = None) -> Consent:
        consent = self._require(consent_id)
        consent.authorise(now=now or datetime.now(timezone.utc))
        return consent

    def revoke(self, consent_id: str) -> Consent:
        consent = self._require(consent_id)
        consent.revoke()
        return consent

    def _require(self, consent_id: str) -> Consent:
        consent = self._consents.get(consent_id)
        if consent is None:
            raise ValidationError(f"Consentimiento inexistente: {consent_id}")
        return consent
