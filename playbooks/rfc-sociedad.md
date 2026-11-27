# Paso: rfc-sociedad

**Objetivo:** inscribir la SAS en el RFC y obtener la Constancia de Situación Fiscal.
**Intervención:** firma y, según la modalidad vigente, **cita presencial**.

## Modalidad: por confirmar (ver `requisitos/2027.yaml → tramites.rfc_sociedad`)
Las fuentes de 2026 se contradicen:
- **Presencial** (AMCP, con fundamento en Anexo 2 RMF 2026, ficha 7/CFF): cita en citas.sat.gob.mx, dentro del mes siguiente a la firma.
- **En línea** (página del SAT, sin fecha): integrada en gob.mx/tuempresa con acuse único.

El agente **primero revisa** si el portal de tuempresa ofrece la inscripción en línea. Si no, sigue la ruta presencial.

## Ruta presencial: lo que prepara el agente
- Contrato social de la SE + archivo `.xlsx` con RFC, CURP y nombre de cada accionista (lo genera desde el expediente).
- Lista de documentos: identificación oficial vigente del representante y contrato social que lo designa.
- Actividades económicas: `empresa.actividades_sat`. **No uses claves SCIAN directamente**: el SAT tiene su
  propio catálogo. El agente propone el equivalente y la persona lo confirma en ventanilla.
- Ayuda para sacar la cita: el agente llena el formulario hasta el captcha. **La persona resuelve el captcha.**

## Resultado
Acuse de inscripción, Constancia de Situación Fiscal (PDF) y `empresa.rfc` en el expediente.

_Última verificación: 2026-11-26 (solo fuentes documentales; falta probarlo en vivo)._
