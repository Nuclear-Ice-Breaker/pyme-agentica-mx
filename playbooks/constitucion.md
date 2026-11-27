# Paso: constitucion

**Objetivo:** constituir la SAS y quedar inscrita en el Registro Público de Comercio.
**Portal:** https://www.gob.mx/tuempresa (Sociedad por Acciones Simplificada).
**Intervención:** firma con e.firma de **todos** los accionistas.

## Datos del expediente
- `empresa.denominacion_autorizada`, `empresa.objeto_social`, `empresa.domicilio_fiscal`
- `accionistas[*]` (nombre, CURP, RFC, domicilio, porcentaje)
- `representante_legal`

## Flujo (verificar en vivo)
1. Acceso con e.firma del accionista que tiene la denominación autorizada.
2. Vincular la autorización de denominación.
3. Capturar accionistas y porcentajes, administrador/representante, domicilio y objeto social.
4. Revisar con la persona el **contrato social generado** (estatutos tipo) antes de firmar. Es un acto jurídico:
   la persona lo lee y lo aprueba.
5. Cada accionista firma desde su propia sesión (si son varios, el agente le envía al orquestador la lista de quién falta).
6. Descargar contrato social y boleta de inscripción en el RPC a `evidencia/`.
7. Registrar `empresa.fecha_constitucion` y marcar el paso como `hecho`.

## Ojo
- Corre el plazo para el RFC (dentro del mes siguiente a la firma, si es presencial). El orquestador agenda la cita en cuanto este paso termina.
- Ejecuta `pyme recordatorios` en cuanto haya fecha de constitución.

_Última verificación: pendiente._
