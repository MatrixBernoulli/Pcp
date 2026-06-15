# Plan de Negocios — PCP SpA

> Startup fintech chilena · Iniciador de Pagos · Capital semilla ≈ **1.000 UF**
> Documento de trabajo · Valor UF referencial: **$39.250** (≈ **CLP 39,25 MM** ≈ **USD 42.000**)

---

## 1. Resumen ejecutivo

**PCP (Plataforma de Cobros y Pagos)** es un iniciador de pagos que permite a
comercios chilenos —especialmente **PYMEs y e-commerce**— cobrar mediante
**transferencia bancaria (TEF)** iniciada con un clic, al amparo de la **Ley
Fintech 21.521** y el **Sistema de Finanzas Abiertas**.

**Propuesta de valor:** cobrar por transferencia a una **comisión de ~0,89%**
(vs. 1,19%–3,5% de tarjetas), con **abono directo y rápido** a la cuenta del
comercio, sin tomar custodia de fondos y con conciliación automática.

Con **1.000 UF** de capital, el objetivo de los primeros 12 meses es: validar el
producto con un MVP conectado a 2–3 bancos vía SFA, alcanzar los primeros
**$300–500 MM CLP de volumen mensual transado (GMV)** con un grupo de comercios
piloto, y llegar a una ronda **seed** en posición de fuerza.

---

## 2. Problema

1. **Costo de aceptar pagos digitales**: las comisiones de tarjeta (merchant
   discount) y los tiempos de abono erosionan el margen de las PYMEs.
2. **Conciliación manual** de transferencias: hoy muchos comercios reciben TEF
   "a mano" y deben conciliar contra pedidos, lo que es lento y propenso a error.
3. **Fricción del checkout** por transferencia tradicional: el cliente copia
   datos, monta el monto y adjunta comprobante.

## 3. Solución

PCP entrega:

- **Checkout de transferencia en un clic** con consentimiento SFA y autenticación
  del banco del cliente.
- **Confirmación y conciliación automática** (webhook firmado + referencia única).
- **Tarifa transparente** por transacción, sin costos de instalación.
- **API y SDKs** de integración estilo Stripe (`con_…`, `pay_…`, `Idempotency-Key`).

El **núcleo técnico ya está construido y probado** en este repositorio
(arquitectura hexagonal, ledger de partida doble, simulación de consistencia,
API REST).

## 4. Mercado (Chile)

- Penetración alta de cuentas bancarias y **CuentaRUT** (BancoEstado) → base
  natural de pagadores por transferencia.
- **Tendencia "account-to-account" (A2A)** impulsada globalmente por open finance;
  Chile la habilita con la Ley Fintech y el SFA.
- **TAM/SAM:** el comercio electrónico chileno mueve varios miles de millones de
  USD al año; capturar incluso una fracción del flujo A2A de PYMEs es un mercado
  relevante.
- **SOM inicial (año 1):** 50–150 comercios PYME/e-commerce, GMV objetivo
  **$3.000–6.000 MM CLP** acumulado.

### Competencia y posicionamiento

| Actor | Tipo | Posicionamiento de PCP |
|-------|------|------------------------|
| Transbank / Webpay | Adquirente de tarjetas | PCP es más barato (A2A sin intercambio) |
| Fintoc, Etpay | Iniciadores A2A | Competencia directa; PCP compite en precio, time-to-settle y DX |
| Khipu | Pago por transferencia | PCP ofrece DX moderna + conciliación nativa |
| Flow, MercadoPago | Agregadores | PCP se enfoca en A2A y PYMEs con tarifa plana baja |

Diferenciadores: **precio agresivo para PYME**, **developer experience**,
**conciliación contable nativa** (ledger de partida doble) y foco vertical.

## 5. Modelo de negocio y pricing

Ingreso = **comisión por transacción exitosa**. Planes (en `application/fees.py`):

| Plan | Comisión | Mínimo | Público |
|------|----------|--------|---------|
| `standard` | 0,89% | $60 | comercios generales |
| `pyme` | 0,69% | $45 | alto volumen |
| `flat` | $120 fijo | $120 | tickets altos |

Ingresos secundarios futuros: payouts/dispersión, links de pago, suscripciones,
analítica y financiamiento (factoring sobre flujo conciliado).

## 6. Unit economics (escenario base)

Supuestos: plan `standard` (0,89%), **ticket promedio $25.000**, costo variable
por TEF (APIs SFA/bancarias + infraestructura) ≈ **$55**.

| Métrica | Valor |
|---------|-------|
| Comisión por transacción | $25.000 × 0,89% ≈ **$222** |
| Costo variable por transacción | **$55** |
| **Margen de contribución por transacción** | **≈ $167 (≈ 0,67% del ticket)** |
| Margen de contribución sobre ingreso | ≈ **75%** |

**Punto de equilibrio operacional (burn ~$3,0 MM/mes):**
$3.000.000 / $167 ≈ **~18.000 transacciones/mes**, equivalentes a un **GMV de
~$450 MM CLP/mes**. Alcanzable con ~40–80 comercios activos de tamaño medio.

## 7. Uso de los fondos (1.000 UF ≈ $39,25 MM)

Estrategia **lean**: el capital financia llegar de MVP a primeros ingresos y a una
ronda seed. Horizonte de caja ≈ **9–11 meses**.

| Partida | UF | CLP aprox. | % |
|---------|----|-----------:|---:|
| Producto y tecnología (2 devs part-time/equity + infra cloud) | 360 | $14,1 MM | 36% |
| Legal, constitución SpA, asesoría regulatoria CMF/SFA | 180 | $7,1 MM | 18% |
| Cumplimiento (KYB/AML, datos, ciberseguridad inicial) | 120 | $4,7 MM | 12% |
| Comercial y marketing (pilotos, contenidos, ventas) | 150 | $5,9 MM | 15% |
| Operación e infraestructura (hosting, monitoreo, herramientas) | 90 | $3,5 MM | 9% |
| Reserva / contingencia | 100 | $3,9 MM | 10% |
| **Total** | **1.000** | **$39,25 MM** | **100%** |

> Nota: las exigencias formales de **capital/garantía** ante la CMF para un
> iniciador (que **no custodia fondos**) se asumen acotadas; deben confirmarse con
> la NCG vigente. La estrategia contempla **levantar seed** antes de la
> autorización plena si el requerimiento patrimonial supera la caja disponible.

## 8. Proyección financiera (resumen 18 meses)

Hitos de GMV mensual y su traducción a ingresos (plan mix ≈ 0,80% efectivo):

| Mes | GMV mensual | Transacciones (~$25k) | Ingreso mensual | Costo var. | Margen contrib. |
|-----|------------:|----------------------:|----------------:|-----------:|----------------:|
| M3 (MVP) | $50 MM | 2.000 | $0,40 MM | $0,11 MM | $0,29 MM |
| M6 | $180 MM | 7.200 | $1,44 MM | $0,40 MM | $1,04 MM |
| M9 | $350 MM | 14.000 | $2,80 MM | $0,77 MM | $2,03 MM |
| M12 | $550 MM | 22.000 | $4,40 MM | $1,21 MM | $3,19 MM |
| M18 | $1.100 MM | 44.000 | $8,80 MM | $2,42 MM | $6,38 MM |

Hacia **M12–M14** el margen de contribución cubre el burn operacional (~$3 MM),
acercando el **break-even** y validando la tesis para la ronda seed
(objetivo: **5.000–10.000 UF**).

## 9. Ruta regulatoria y de producto (roadmap)

| Trimestre | Producto | Regulatorio |
|-----------|----------|-------------|
| T1 | MVP API + checkout + sandbox SFA | Constitución SpA; inicio expediente CMF |
| T2 | Pilotos con 10–20 comercios; conciliación | Implementar KYB/AML; políticas de datos |
| T3 | Conexión a 2–3 bancos productivos; SDKs | Avance inscripción/autorización CMF |
| T4 | Escala comercial; dashboard; payouts | Autorización para operar; auditoría |

## 10. Equipo y organización

Equipo fundador lean (founder técnico + founder comercial), desarrolladores por
equity/part-time y asesoría legal externa. Cultura de **ingeniería verificable**:
la consistencia financiera se prueba automáticamente (ver `simulation/`).

## 11. KPIs

- **GMV** y **n.º de transacciones exitosas** (norte).
- **Take rate** efectivo y **margen de contribución por transacción**.
- **Tasa de éxito del TEF** (`SETTLED / iniciados`) y latencia de liquidación.
- **CAC / LTV** por comercio, churn y NRR.
- **Burn mensual** y **runway**.

## 12. Riesgos y mitigaciones

| Riesgo | Mitigación |
|--------|------------|
| Plazos/requisitos regulatorios de la CMF | Asesoría temprana; diseño "no custodia"; buffer de caja; raise seed |
| Dependencia de las APIs SFA de bancos | Multi-banco; degradación elegante; reintentos idempotentes |
| Capital reducido (1.000 UF) | Operación lean; foco en un vertical; hitos para seed |
| Fraude / contracargos | Screening, límites, firma, monitoreo; reverso contable soportado |
| Competencia (Fintoc/Etpay/Khipu) | Precio PYME + DX + conciliación nativa como diferenciadores |

## 13. Conclusión

Con **1.000 UF**, una arquitectura ya construida y verificable, y un mercado
habilitado por la Ley Fintech, PCP puede llegar a **producto validado y primeros
ingresos** de forma lean, posicionándose para una ronda seed que financie la
autorización plena y la escala comercial.

---
*Las cifras son ilustrativas y deben ajustarse con datos reales de costos
bancarios SFA, conversión comercial y requisitos definitivos de la CMF.*
