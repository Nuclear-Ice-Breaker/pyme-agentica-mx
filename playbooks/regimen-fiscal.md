# Paso: regimen-fiscal

**Objetivo:** dejar la sociedad en el régimen correcto **para 2027** y decidir la opción de IVA al 7%.
**Intervención:** decisión de la persona con su contador + firma del aviso.

## Lo que cambió con la reforma fiscal 2027 (DOF 2026-11-13, vigor 2027-01-01)
- **RESICO PM deja de ser obligatorio** (LISR art. 206: "deberán" → "podrán"). Tope: de 35 a **50 millones**.
  Solo sociedades constituidas únicamente por personas físicas (una SAS cumple).
- **Deducción de inversiones en RESICO PM:** se duplican los porcentajes; equipo de cómputo al 100% desde 2027.
- **IVA opcional al 7%** para RESICO (LIF 2027 art. 25 fr. XVIII): 7% sobre lo cobrado, pago definitivo, sin acreditar IVA.
  Al cliente se le sigue trasladando 16%. Conviene si el IVA de tus gastos es menor al 9% de lo cobrado.
  Aviso dentro de los 30 días siguientes al primer cobro del año.
- **Anticipos de servicios** (suscripciones anuales, licencias, rentas) se deducen conforme se usan.
- **Pagos al extranjero** (SaaS, nube): deducción condicionada a enterar la retención en el mismo ejercicio.

## Ojo con el calendario
- Una SAS constituida en **2026** queda en RESICO PM obligatorio por 2026.
- La forma de salir u optar en 2027 depende de la **RMF 2027** (pendiente de publicarse a la fecha de esta versión).
  El agente revisa `requisitos/2027.yaml → pendientes_globales` antes de ejecutar este paso.

## Lo que hace el agente
1. Con `empresa.ingresos_estimados_anuales_mxn` y una estimación de gastos con IVA, arma una comparación simple
   (RESICO vs general; IVA 16% acreditable vs 7% definitivo) **como insumo para el contador, no como asesoría**.
2. Prepara el aviso de actualización de obligaciones en el portal del SAT y se detiene antes de la firma.

_Última verificación: 2026-11-26 (fuentes secundarias; verificar contra el DOF y la RMF 2027)._
