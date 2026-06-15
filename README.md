# PCP — Iniciador de Pagos para Chile 🇨🇱

**PCP (Plataforma de Cobros y Pagos)** es un *Iniciador de Pagos* (PISP) construido
sobre el marco de la **Ley Fintech 21.521** y el **Sistema de Finanzas Abiertas
(SFA / Open Finance)** de Chile. Permite a un comercio cobrar a sus clientes
iniciando una **transferencia electrónica de fondos (TEF)** directamente desde la
cuenta bancaria del pagador, sin tomar custodia del dinero y a un costo muy
inferior al de la adquirencia de tarjetas.

Este repositorio contiene:

1. Una **arquitectura de software completa y ejecutable** (hexagonal / puertos y
   adaptadores) lista para usar.
2. Un **motor de simulación** que ejecuta miles de operaciones y **verifica los
   invariantes de consistencia** de la infraestructura (conservación de dinero,
   contabilidad de partida doble, idempotencia, coherencia de estados).
3. Un **plan de negocios** de una startup fintech chilena con ~**1.000 UF** de
   capital semilla → ver [`docs/BUSINESS_PLAN.md`](docs/BUSINESS_PLAN.md).

---

## ¿Qué es un Iniciador de Pagos?

En el modelo de finanzas abiertas, el iniciador **no mueve ni custodia fondos
propios**: con el **consentimiento explícito** del pagador, instruye a su banco
para que ejecute un pago hacia la cuenta del comercio. El flujo canónico es:

```
  Pagador            PCP (Iniciador)            Banco del pagador        Comercio
    │                      │                          │                    │
    │   compra / checkout  │                          │                    │
    │─────────────────────▶│                          │                    │
    │                      │  crea CONSENTIMIENTO     │                    │
    │   autoriza el pago   │                          │                    │
    │─────────────────────▶│  AUTHORISED              │                    │
    │                      │  inicia TEF ───────────▶ │                    │
    │                      │                          │  abona neto ─────▶ │
    │                      │  SETTLED + webhook        │  abona comisión▶PCP│
    │◀─────────────────────│◀─────────────────────────│                    │
```

---

## Quickstart

Requisitos: Python 3.11+.

```bash
# 1) Instalar dependencias
make install            # o: pip install -e ".[dev]"

# 2) Correr la simulación de consistencia (1.000 operaciones)
make sim                # o: python scripts/run_simulation.py 1000 2026

# 3) Correr la suite de pruebas
make test               # 35 pruebas

# 4) Levantar la API (Swagger UI en http://localhost:8000/docs)
make api
```

### Salida típica de la simulación

```
 Operaciones generadas : 1,000
 Liquidadas (SETTLED)  : 908
 Fallidas (FAILED)     : 20
 Rechazadas (REJECTED) : 72
 Volumen bruto         : $372.420.995 CLP
 Ingresos por comisión : $1.668.231 CLP
──────────────────────────────────────────────
CONSISTENCIA OK
  ✓  ledger_partida_doble_balanceado
  ✓  conservacion_de_dinero_en_red
  ✓  ingresos_comision_consistentes
  ✓  desglose_bruto_neto_comision
  ✓  sin_asientos_duplicados
  ✓  coherencia_pago_consentimiento
  ✓  conteo_pagos_reconcilia
  ✓  conciliacion_payout_comercios
```

---

## Arquitectura (resumen)

```
src/pcp/
├── domain/         Núcleo de negocio puro (sin dependencias externas)
│   ├── money.py        Money (CLP) y UF + conversor
│   ├── rut.py          Validación de RUT (módulo 11)
│   ├── enums.py        Máquinas de estado de consentimiento y pago
│   ├── consent.py      Agregado Consentimiento (modelo SFA)
│   └── payment.py      Agregado Pago + desglose de tarifas
├── application/    Casos de uso y puertos (interfaces)
│   ├── ports.py        Interfaces: BankConnector, repositorios…
│   ├── fees.py         Planes tarifarios
│   ├── consent_service.py
│   └── payment_service.py   Orquestación + idempotencia + atomicidad
├── adapters/       Infraestructura (implementaciones de los puertos)
│   ├── bank/           Red bancaria simulada (TEF) con conservación de dinero
│   ├── ledger/         Ledger de PARTIDA DOBLE (núcleo de consistencia)
│   ├── repositories/   Persistencia en memoria
│   └── security/       Firma HMAC de webhooks
├── api/            FastAPI (REST)
├── simulation/     Generador de escenarios + verificación de invariantes
└── container.py    Composition root (cableado de dependencias)
```

Detalle completo en [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## ¿Cómo se garantiza la consistencia?

El sistema usa un **ledger de partida doble**: cada liquidación genera un asiento
balanceado (`bruto = neto + comisión`), de modo que la suma global de todas las
líneas contables es **siempre 0**. La red bancaria simulada mueve dinero solo
entre cuentas existentes, por lo que su **saldo agregado es invariante**. El
motor de simulación verifica 8 invariantes tras correr miles de operaciones con
fallos y reintentos. Ver [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md#consistencia).

---

## Cumplimiento regulatorio

Resumen del encaje con la Ley 21.521, el rol de la CMF y el SFA en
[`docs/COMPLIANCE.md`](docs/COMPLIANCE.md). **Aviso:** el contenido regulatorio es
referencial y educativo; antes de operar debe validarse con asesoría legal y con
la normativa vigente de la CMF.

---

## Plan de negocios

Modelo de una fintech chilena con **1.000 UF** de capital, unit economics, uso de
fondos, proyección y ruta regulatoria en
[`docs/BUSINESS_PLAN.md`](docs/BUSINESS_PLAN.md).

---

## Licencia

MIT. Ver encabezado de `pyproject.toml`.
