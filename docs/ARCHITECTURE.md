# Arquitectura — PCP Iniciador de Pagos

## 1. Principios

PCP sigue una **arquitectura hexagonal (puertos y adaptadores)** con separación
estricta en capas:

| Capa | Responsabilidad | Depende de |
|------|-----------------|------------|
| `domain/` | Reglas de negocio puras, objetos de valor, agregados, máquinas de estado | Nada (solo stdlib) |
| `application/` | Casos de uso, orquestación, **puertos** (interfaces) | `domain` |
| `adapters/` | Implementaciones concretas de los puertos (banco, ledger, repos, seguridad) | `application`, `domain` |
| `api/` | Exposición HTTP (FastAPI) | `application`, `adapters` vía `container` |
| `simulation/` | Generación de carga y verificación de invariantes | todo |

La **regla de dependencia** apunta siempre hacia adentro: el dominio nunca
importa infraestructura. Esto permite reemplazar el banco simulado por un
conector real a la API SFA de un banco, o la persistencia en memoria por
PostgreSQL, **sin tocar la lógica de negocio**.

## 2. Modelo de dominio

### Objetos de valor

- **`Money`** — montos en **pesos enteros** (el CLP no usa decimales en la
  operación). Elimina por diseño los errores de punto flotante. Toda operación
  valida la moneda.
- **`UF` + `UFConverter`** — la Unidad de Fomento se modela aparte porque su
  valor en CLP es externo y diario.
- **`Rut`** — valida el dígito verificador con módulo 11.

### Agregados y máquinas de estado

**Consentimiento** (`ConsentStatus`):

```
AWAITING_AUTHORISATION ──▶ AUTHORISED ──▶ CONSUMED
        │  │  │                 │  │  └▶ (pago liquidado)
        │  │  └▶ EXPIRED        │  └▶ REVOKED
        │  └▶ REVOKED           └▶ REJECTED / EXPIRED
        └▶ REJECTED
```

**Pago** (`PaymentStatus`):

```
PENDING ──▶ AUTHORISED ──▶ SETTLED ──▶ REVERSED
   │  │          │  │
   │  └▶ FAILED  │  └▶ FAILED
   └▶ REJECTED   └▶ REJECTED
```

Las transiciones permitidas se declaran explícitamente en `domain/enums.py`.
Cualquier transición ilegal lanza `InvalidStateTransition`: es imposible, por
ejemplo, liquidar un pago que nunca fue autorizado.

## 3. Flujo de iniciación (caso de uso central)

`application/payment_service.py::PaymentService.initiate`:

1. **Idempotencia** — si la `Idempotency-Key` ya existe, devuelve el pago previo
   (replay seguro, sin nuevos efectos).
2. Valida que el **consentimiento esté `AUTHORISED`**.
3. Calcula el **desglose de tarifa** (`bruto = neto + comisión`).
4. Instruye el **TEF** al `BankConnector` (puerto).
5. Según el resultado:
   - **rechazado** → pago `REJECTED`, consentimiento `REJECTED`, **sin asiento**.
   - **aceptado pero no liquidado** → pago `FAILED`, **sin asiento**.
   - **liquidado** → registra **asiento de partida doble**, pago `SETTLED`,
     consentimiento `CONSUMED`.

El asiento contable se escribe **solo** cuando el banco confirma la liquidación:
así nunca hay dinero "contabilizado" que no se haya movido realmente.

## 4. Consistencia

### Ledger de partida doble (`adapters/ledger/double_entry.py`)

Cada línea lleva un monto firmado (`+` DEBE, `−` HABER). Un asiento es válido solo
si **sus líneas suman 0**. Como todo asiento está balanceado, vale la invariante
global:

> La suma de **todas** las líneas de **todos** los asientos es siempre **0**.

Asiento de una liquidación:

| Cuenta | Monto | Tipo |
|--------|-------|------|
| `clearing:<cuenta_pagador>` | `+ bruto` | DEBE |
| `payout:<merchant_id>` | `− neto` | HABER |
| `revenue:pcp_fees` | `− comisión` | HABER |

Suma = `bruto − neto − comisión = 0` (porque `bruto = neto + comisión`).

### Conservación en la red bancaria

El simulador mueve dinero solo entre cuentas existentes (debita al pagador,
acredita al comercio y a la cuenta de comisiones de PCP). Por lo tanto el
**saldo agregado de la red es constante** tras cada TEF.

### Invariantes verificados por la simulación

`simulation/consistency.py` comprueba, tras correr el escenario:

1. `ledger_partida_doble_balanceado` — suma global de líneas = 0.
2. `conservacion_de_dinero_en_red` — saldo total inicial = final.
3. `ingresos_comision_consistentes` — ledger = suma de comisiones = saldo de la
   cuenta PCP (triple verificación).
4. `desglose_bruto_neto_comision` — agregados cuadran.
5. `sin_asientos_duplicados` — un asiento por liquidación (idempotencia contable).
6. `coherencia_pago_consentimiento` — estados compatibles entre agregados.
7. `conteo_pagos_reconcilia` — creados = liquidados + fallidos + rechazados.
8. `conciliacion_payout_comercios` — abonos en ledger = neto liquidado.

## 5. Idempotencia (doble barrera)

- **Servicio**: la `Idempotency-Key` se persiste con el pago; un replay devuelve
  el mismo objeto. Reusar la clave con otro consentimiento lanza
  `DuplicateIdempotencyKey`.
- **Ledger**: cada `payment_id` se asienta una sola vez (`settlement_count`).

## 6. Seguridad

- **Firma HMAC-SHA256** de webhooks (`adapters/security/signing.py`) con ventana
  temporal anti-replay, igual patrón que Stripe/Khipu.
- Validación estricta de entrada (RUT, montos, moneda) en el dominio.
- El endpoint de utilidades de simulación se deshabilita en `production`.

## 7. Extensión a producción

| Componente actual | Reemplazo en producción |
|-------------------|-------------------------|
| `SimulatedBankingNetwork` | Conector a la API SFA de cada banco (OAuth2/FAPI) |
| `InMemory*Repository` | Adaptador PostgreSQL (mismo puerto) |
| Webhooks en memoria | Cola (SQS/Kafka) + reintentos con backoff |
| `Settings` por env | Gestor de secretos (Vault / AWS Secrets Manager) |

Solo cambia el **composition root** (`container.py`); la lógica de negocio
permanece intacta.
