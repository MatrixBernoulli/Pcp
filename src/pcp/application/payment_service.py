"""Caso de uso central: iniciación y liquidación de un pago.

Orquesta dominio + puertos garantizando los invariantes de consistencia:

* **Idempotencia**: una misma ``idempotency_key`` devuelve el pago existente y
  jamás genera un segundo asiento contable.
* **Atomicidad lógica**: el asiento en el ledger se registra solo si el banco
  confirma la liquidación; si falla, el pago queda FAILED/REJECTED sin asiento.
* **Conservación**: el desglose ``gross == net + fee`` se valida en el dominio y
  se refleja en un asiento de partida doble balanceado.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pcp.domain.account import BankAccount, Merchant
from pcp.domain.consent import Consent
from pcp.domain.enums import ConsentStatus
from pcp.domain.errors import (
    ConsentNotAuthorised,
    DuplicateIdempotencyKey,
    ValidationError,
)
from pcp.domain.payment import Payment

from .fees import get_plan
from .ports import (
    BankConnector,
    ConsentRepository,
    MerchantRepository,
    PaymentRepository,
    TransferInstruction,
)


class PaymentService:
    def __init__(
        self,
        *,
        payments: PaymentRepository,
        consents: ConsentRepository,
        merchants: MerchantRepository,
        bank: BankConnector,
        ledger,  # LedgerPort (importación tardía para evitar ciclo)
        fee_collection_account: BankAccount,
    ) -> None:
        self._payments = payments
        self._consents = consents
        self._merchants = merchants
        self._bank = bank
        self._ledger = ledger
        self._fee_account = fee_collection_account

    def initiate(
        self,
        *,
        consent_id: str,
        idempotency_key: str | None = None,
        now: datetime | None = None,
    ) -> Payment:
        now = now or datetime.now(timezone.utc)

        # 1) Idempotencia: replay seguro.
        if idempotency_key:
            existing = self._payments.get_by_idempotency_key(idempotency_key)
            if existing is not None:
                if existing.consent_id != consent_id:
                    raise DuplicateIdempotencyKey(
                        f"La clave {idempotency_key} ya se usó para otro consentimiento."
                    )
                return existing

        consent = self._consents.get(consent_id)
        if consent is None:
            raise ValidationError(f"Consentimiento inexistente: {consent_id}")
        if consent.status != ConsentStatus.AUTHORISED:
            raise ConsentNotAuthorised(
                f"Consentimiento {consent_id} no autorizado (estado {consent.status.value})."
            )

        merchant = self._merchants.get(consent.merchant_id)
        if merchant is None:
            raise ValidationError(f"Comercio inexistente: {consent.merchant_id}")

        fees = get_plan(merchant.fee_plan).quote(consent.amount)

        payment = Payment(
            consent_id=consent.id,
            merchant_id=merchant.id,
            debtor_account=consent.debtor_account,
            creditor_account=merchant.payout_account,
            fees=fees,
            idempotency_key=idempotency_key,
        )
        self._payments.add(payment)

        # 2) Instruir el TEF al banco.
        instruction = TransferInstruction(
            debtor_account=consent.debtor_account,
            creditor_account=merchant.payout_account,
            fee_collection_account=self._fee_account,
            gross=fees.gross,
            net=fees.net,
            fee=fees.fee,
            reference=consent.reference,
            payment_id=payment.id,
        )
        result = self._bank.initiate_transfer(instruction)

        if not result.accepted:
            payment.reject(result.reason or "rechazado por el banco", now=now)
            consent.reject(now=now)
            return payment

        payment.authorise(result.transfer_id or "", now=now)

        if not result.settled:
            payment.fail(result.reason or "no liquidado", now=now)
            consent.reject(now=now)
            return payment

        # 3) Registrar asiento contable balanceado y consumir el consentimiento.
        self._ledger.record_settlement(payment)
        payment.settle(now=now)
        consent.consume(now=now)
        return payment
