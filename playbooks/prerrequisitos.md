# Paso: prerrequisitos

**Objetivo:** confirmar antes de tocar cualquier portal que el trámite no se va a caer a la mitad.
**Automatizable:** total. **Intervención:** ninguna.

## Qué hace el agente
1. `pyme validar expediente.json`. Si hay errores, se detiene y los reporta.
2. Para cada `faltante`, el orquestador lo pregunta **una vez**, lo guarda en el expediente y vuelve a validar.
3. Revisa que la e.firma de cada accionista tenga más de 60 días de vigencia (el proceso completo puede tardar semanas).
4. Confirma con la persona que cada accionista está **inscrito y activo en el RFC** (lo puede consultar en su Constancia de Situación Fiscal).

## Resultado
`estado.json` → `prerrequisitos: hecho` con el resumen de validación como evidencia.

_Última verificación: 2026-11-26_
