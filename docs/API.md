# API REST — PCP Iniciador de Pagos

Base URL (local): `http://localhost:8000` · Documentación interactiva: `/docs`

Levantar: `make api` (o `PYTHONPATH=src uvicorn pcp.api.app:app --reload`).

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del servicio y del ledger |
| POST | `/v1/merchants` | Crear comercio |
| GET | `/v1/merchants/{id}` | Obtener comercio |
| POST | `/v1/consents` | Crear consentimiento de pago |
| POST | `/v1/consents/{id}/authorise` | Autorizar (simula la aprobación del pagador) |
| POST | `/v1/consents/{id}/revoke` | Revocar consentimiento |
| POST | `/v1/payments` | Iniciar pago (header `Idempotency-Key`) |
| GET | `/v1/payments/{id}` | Obtener pago |
| GET | `/v1/ledger/trial-balance` | Balance de comprobación del ledger |
| POST | `/v1/_sim/accounts` | **(dev)** abrir/fondear cuenta simulada |

## Flujo completo (curl)

```bash
# 1) Crear comercio
MERCHANT=$(curl -s -X POST localhost:8000/v1/merchants -H 'Content-Type: application/json' -d '{
  "legal_name": "Café Central SpA",
  "rut": "76543210-1",
  "fee_plan": "standard",
  "payout_account": {
    "bank_code": "037", "account_number": "55555555",
    "account_type": "CUENTA_CORRIENTE",
    "holder_rut": "76543210-1", "holder_name": "Café Central SpA"
  }
}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["id"])')

# 2) Fondear la cuenta del pagador (solo entorno dev)
curl -s -X POST localhost:8000/v1/_sim/accounts -H 'Content-Type: application/json' -d '{
  "account": {
    "bank_code": "012", "account_number": "44444444",
    "account_type": "CUENTA_RUT",
    "holder_rut": "15888999-7", "holder_name": "Ana Cliente"
  },
  "initial_balance_clp": 100000
}'

# 3) Crear consentimiento
CONSENT=$(curl -s -X POST localhost:8000/v1/consents -H 'Content-Type: application/json' -d "{
  \"merchant_id\": \"$MERCHANT\",
  \"amount_clp\": 19990,
  \"reference\": \"Pedido #123\",
  \"debtor_account\": {
    \"bank_code\": \"012\", \"account_number\": \"44444444\",
    \"account_type\": \"CUENTA_RUT\",
    \"holder_rut\": \"15888999-7\", \"holder_name\": \"Ana Cliente\"
  }
}" | python3 -c 'import sys,json;print(json.load(sys.stdin)["id"])')

# 4) Autorizar el consentimiento
curl -s -X POST localhost:8000/v1/consents/$CONSENT/authorise

# 5) Iniciar el pago (idempotente)
curl -s -X POST localhost:8000/v1/payments \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: abc-123' \
  -d "{\"consent_id\": \"$CONSENT\"}"

# 6) Verificar la consistencia del ledger
curl -s localhost:8000/v1/ledger/trial-balance
```

Respuesta de un pago liquidado:

```json
{
  "id": "pay_…",
  "consent_id": "con_…",
  "merchant_id": "mer_…",
  "status": "SETTLED",
  "rail": "TEF",
  "fees": { "gross_clp": 19990, "fee_clp": 178, "net_clp": 19812 },
  "bank_transfer_id": "tef_…"
}
```

## Códigos de error

Los errores de dominio devuelven `{ "error": "...", "code": "..." }`:

| Código | Significado |
|--------|-------------|
| `validation_error` / `invalid_rut` | Entrada inválida (422) |
| `consent_not_authorised` | El consentimiento no está autorizado (409) |
| `invalid_state_transition` | Transición de estado ilegal (409) |
| `idempotency_conflict` | Misma clave con datos distintos (409) |
| `not_found` | Recurso inexistente (404) |
