# Cumplimiento Regulatorio — PCP

> **Aviso importante.** Este documento es **referencial y educativo**. No
> constituye asesoría legal. Las cifras, plazos y requisitos deben validarse
> contra la normativa vigente de la **Comisión para el Mercado Financiero (CMF)**
> y con asesoría legal especializada antes de operar.

## 1. Marco legal

- **Ley N° 21.521 — "Ley Fintech"** (publicada el 4 de enero de 2023). Crea el
  marco para los **servicios financieros tecnológicos** y el **Sistema de
  Finanzas Abiertas (SFA)**, y entrega a la CMF la facultad de regular,
  autorizar y fiscalizar.
- **Normas de Carácter General (NCG)** dictadas por la CMF que detallan el
  registro, las exigencias de capital/garantías, gobernanza, gestión de riesgos
  y los estándares técnicos del SFA.

## 2. Actividad regulada: Iniciación de Pagos

La Ley Fintech reconoce, entre los servicios sujetos a registro/autorización, la
**iniciación de pagos**. El **Iniciador de Pagos (IP)**:

- Inicia órdenes de pago **a solicitud y con consentimiento del cliente**.
- **No toma custodia de los fondos** del pagador (a diferencia de un emisor de
  medios de pago o un proveedor de cuentas). El dinero fluye directamente desde
  la cuenta del pagador a la del comercio.
- Por no custodiar fondos, sus exigencias de **capital y garantías** son
  comparativamente menores que las de actividades que sí manejan dinero de
  terceros.

> El modelo de PCP (no custodia; abono directo banco→comercio) está diseñado
> precisamente para encuadrar en esta categoría de menor carga de capital.

## 3. Sistema de Finanzas Abiertas (SFA)

El SFA obliga a las instituciones a compartir, mediante **APIs estandarizadas** y
con consentimiento del cliente, información y la capacidad de **iniciar pagos**.
Actores: **proveedores de información**, **proveedores de cuentas**, **proveedores
de servicios basados en información** y **proveedores de iniciación de pagos**
(rol de PCP). La implementación es **gradual**, por fases definidas por la CMF.

PCP se conecta como **PISP** consumiendo las APIs de iniciación de pago de los
bancos adheridos (autenticación fuerte del cliente, OAuth2/FAPI, gestión de
consentimientos).

## 4. Cómo el diseño de PCP soporta el cumplimiento

| Requisito regulatorio | Soporte en la arquitectura |
|-----------------------|----------------------------|
| Consentimiento explícito y trazable | Agregado `Consent` con historial de estados y expiración |
| No custodia de fondos | El TEF abona directo banco→comercio; PCP solo cobra comisión |
| Trazabilidad y auditoría | Ledger de partida doble + historial de transiciones por agregado |
| Autenticación fuerte / firma | HMAC de webhooks; puntos de extensión OAuth2/FAPI |
| Idempotencia y no repudio | `Idempotency-Key` + firma temporal anti-replay |
| Prevención de LA/FT (UAF) | Puntos de extensión para KYC/KYB y screening (ver §5) |
| Conciliación y reportería | `trial_balance`, conservación verificable, reportes por comercio |

## 5. Obligaciones operativas a implementar antes de producción

- **Inscripción en el Registro** de la CMF y obtención de la autorización para
  operar como iniciador de pagos.
- **Prevención de lavado de activos** (Ley 19.913): debida diligencia de
  comercios (KYB), reporte de operaciones sospechosas a la **UAF**.
- **Protección de datos personales** (Ley 19.628 y su reforma): minimización,
  consentimiento, seguridad de la información.
- **Ciberseguridad y continuidad operacional**: estándares de la CMF, registro
  de incidentes, pruebas de resiliencia.
- **Gobierno corporativo y gestión de riesgos** proporcionales al tamaño.

## 6. Disclaimer

El software de este repositorio es una **referencia técnica**. La habilitación
regulatoria efectiva requiere cumplir íntegramente la normativa de la CMF
vigente al momento de operar y contar con asesoría legal y de cumplimiento.
