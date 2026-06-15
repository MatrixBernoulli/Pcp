"""Esquemas Pydantic de entrada/salida de la API."""

from __future__ import annotations

from pydantic import BaseModel, Field

from pcp.domain.account import AccountType, BankAccount, Merchant
from pcp.domain.consent import Consent
from pcp.domain.payment import Payment
from pcp.domain.rut import Rut


class BankAccountIn(BaseModel):
    bank_code: str = Field(..., examples=["012"])
    account_number: str = Field(..., examples=["12345678"])
    account_type: AccountType = AccountType.CUENTA_CORRIENTE
    holder_rut: str = Field(..., examples=["12.345.678-5"])
    holder_name: str

    def to_domain(self) -> BankAccount:
        return BankAccount(
            bank_code=self.bank_code,
            account_number=self.account_number,
            account_type=self.account_type,
            holder_rut=Rut.parse(self.holder_rut),
            holder_name=self.holder_name,
        )


class BankAccountOut(BaseModel):
    bank_code: str
    account_number: str
    account_type: AccountType
    holder_rut: str
    holder_name: str

    @classmethod
    def of(cls, a: BankAccount) -> "BankAccountOut":
        return cls(
            bank_code=a.bank_code,
            account_number=a.account_number,
            account_type=a.account_type,
            holder_rut=a.holder_rut.format(),
            holder_name=a.holder_name,
        )


class MerchantIn(BaseModel):
    legal_name: str
    rut: str
    fee_plan: str = "standard"
    payout_account: BankAccountIn


class MerchantOut(BaseModel):
    id: str
    legal_name: str
    rut: str
    fee_plan: str
    active: bool
    payout_account: BankAccountOut

    @classmethod
    def of(cls, m: Merchant) -> "MerchantOut":
        return cls(
            id=m.id,
            legal_name=m.legal_name,
            rut=m.rut.format(),
            fee_plan=m.fee_plan,
            active=m.active,
            payout_account=BankAccountOut.of(m.payout_account),
        )


class ConsentIn(BaseModel):
    merchant_id: str
    amount_clp: int = Field(..., gt=0, examples=[19990])
    reference: str
    debtor_account: BankAccountIn


class ConsentOut(BaseModel):
    id: str
    merchant_id: str
    amount_clp: int
    reference: str
    status: str
    debtor_account: BankAccountOut

    @classmethod
    def of(cls, c: Consent) -> "ConsentOut":
        return cls(
            id=c.id,
            merchant_id=c.merchant_id,
            amount_clp=c.amount.amount,
            reference=c.reference,
            status=c.status.value,
            debtor_account=BankAccountOut.of(c.debtor_account),
        )


class PaymentIn(BaseModel):
    consent_id: str


class FeeOut(BaseModel):
    gross_clp: int
    fee_clp: int
    net_clp: int


class PaymentOut(BaseModel):
    id: str
    consent_id: str
    merchant_id: str
    status: str
    rail: str
    fees: FeeOut
    bank_transfer_id: str | None = None
    failure_reason: str | None = None

    @classmethod
    def of(cls, p: Payment) -> "PaymentOut":
        return cls(
            id=p.id,
            consent_id=p.consent_id,
            merchant_id=p.merchant_id,
            status=p.status.value,
            rail=p.rail.value,
            fees=FeeOut(
                gross_clp=p.fees.gross.amount,
                fee_clp=p.fees.fee.amount,
                net_clp=p.fees.net.amount,
            ),
            bank_transfer_id=p.bank_transfer_id,
            failure_reason=p.failure_reason,
        )


class SimAccountIn(BaseModel):
    """Solo entorno de desarrollo: abre/fondea una cuenta en la red simulada."""

    account: BankAccountIn
    initial_balance_clp: int = 0


class ErrorOut(BaseModel):
    error: str
    code: str
