"""Repositorios en memoria.

Implementan los puertos de persistencia con diccionarios. Son suficientes para
la simulación, las pruebas y un entorno de desarrollo. En producción se
sustituyen por un adaptador PostgreSQL respetando el mismo contrato.
"""

from __future__ import annotations

from pcp.domain.account import Merchant
from pcp.domain.consent import Consent
from pcp.domain.payment import Payment


class InMemoryMerchantRepository:
    def __init__(self) -> None:
        self._data: dict[str, Merchant] = {}

    def add(self, merchant: Merchant) -> None:
        self._data[merchant.id] = merchant

    def get(self, merchant_id: str) -> Merchant | None:
        return self._data.get(merchant_id)

    def list(self) -> list[Merchant]:
        return list(self._data.values())


class InMemoryConsentRepository:
    def __init__(self) -> None:
        self._data: dict[str, Consent] = {}

    def add(self, consent: Consent) -> None:
        self._data[consent.id] = consent

    def get(self, consent_id: str) -> Consent | None:
        return self._data.get(consent_id)

    def list(self) -> list[Consent]:
        return list(self._data.values())


class InMemoryPaymentRepository:
    def __init__(self) -> None:
        self._data: dict[str, Payment] = {}
        self._by_key: dict[str, str] = {}

    def add(self, payment: Payment) -> None:
        self._data[payment.id] = payment
        if payment.idempotency_key:
            self._by_key[payment.idempotency_key] = payment.id

    def get(self, payment_id: str) -> Payment | None:
        return self._data.get(payment_id)

    def get_by_idempotency_key(self, key: str) -> Payment | None:
        payment_id = self._by_key.get(key)
        return self._data.get(payment_id) if payment_id else None

    def list(self) -> list[Payment]:
        return list(self._data.values())
