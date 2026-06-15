"""Pruebas de integración de la API con TestClient."""

import pytest
from fastapi.testclient import TestClient

from pcp.api.app import create_app
from pcp.api.deps import reset_container
from pcp.domain.rut import compute_dv


@pytest.fixture
def client():
    reset_container()
    return TestClient(create_app())


def _rut(body: int) -> str:
    return f"{body}-{compute_dv(body)}"


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["ledger_balanced"] is True


def test_flujo_completo_de_pago(client):
    # 1) Crear comercio.
    merchant = client.post(
        "/v1/merchants",
        json={
            "legal_name": "Café Central SpA",
            "rut": _rut(76_543_210),
            "fee_plan": "standard",
            "payout_account": {
                "bank_code": "037",
                "account_number": "55555555",
                "account_type": "CUENTA_CORRIENTE",
                "holder_rut": _rut(76_543_210),
                "holder_name": "Café Central SpA",
            },
        },
    ).json()

    # 2) Fondear cuenta del pagador (utilidad de simulación).
    payer = {
        "bank_code": "012",
        "account_number": "44444444",
        "account_type": "CUENTA_RUT",
        "holder_rut": _rut(15_888_999),
        "holder_name": "Ana Cliente",
    }
    r = client.post("/v1/_sim/accounts", json={"account": payer, "initial_balance_clp": 100_000})
    assert r.status_code == 201

    # 3) Crear y autorizar consentimiento.
    consent = client.post(
        "/v1/consents",
        json={
            "merchant_id": merchant["id"],
            "amount_clp": 19_990,
            "reference": "Pedido #123",
            "debtor_account": payer,
        },
    ).json()
    client.post(f"/v1/consents/{consent['id']}/authorise")

    # 4) Iniciar pago con clave de idempotencia.
    headers = {"Idempotency-Key": "abc-123"}
    r = client.post("/v1/payments", json={"consent_id": consent["id"]}, headers=headers)
    assert r.status_code == 201
    payment = r.json()
    assert payment["status"] == "SETTLED"
    assert payment["fees"]["gross_clp"] == 19_990
    assert payment["fees"]["net_clp"] + payment["fees"]["fee_clp"] == 19_990

    # 5) Replay idempotente -> mismo pago.
    r2 = client.post("/v1/payments", json={"consent_id": consent["id"]}, headers=headers)
    assert r2.json()["id"] == payment["id"]

    # 6) El ledger sigue balanceado.
    tb = client.get("/v1/ledger/trial-balance").json()
    assert tb["balanced"] is True
    assert tb["settlements"] == 1
    assert tb["revenue_clp"] == payment["fees"]["fee_clp"]


def test_rut_invalido_devuelve_422(client):
    r = client.post(
        "/v1/merchants",
        json={
            "legal_name": "X",
            "rut": "12.345.678-0",
            "payout_account": {
                "bank_code": "037",
                "account_number": "1",
                "account_type": "CUENTA_CORRIENTE",
                "holder_rut": "12.345.678-0",
                "holder_name": "X",
            },
        },
    )
    assert r.status_code == 422
