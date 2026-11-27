# Paso: denominacion

**Objetivo:** obtener la autorización de uso de denominación de la Secretaría de Economía.
**Portal:** https://www.gob.mx/tuempresa (servicio de autorización de denominaciones).
**Intervención:** captcha (si aparece) + firma con e.firma del accionista solicitante.

## Datos del expediente
- `empresa.denominaciones` (en orden; usar la primera con semáforo verde/amarillo aceptado)
- `accionistas[representante_legal]`: nombre, CURP, RFC, correo

## Flujo (verificar en vivo)
1. Abrir el portal e iniciar sesión **con la e.firma del accionista**. El agente se detiene en la pantalla
   de acceso: la persona carga `.cer`/`.key` y teclea la contraseña.
2. Capturar la denominación y el tipo societario (Sociedad por Acciones Simplificada, "S.A.S.").
3. Si la denominación no está disponible, probar la siguiente del expediente **sin preguntar**,
   y registrar cuáles se rechazaron.
4. Detenerse antes de firmar la solicitud: la persona firma.
5. Descargar la autorización (PDF) a `evidencia/` y registrar folio:
   `pyme paso estado.json denominacion hecho --folio <folio> --evidencia evidencia/denominacion.pdf`
6. Guardar `empresa.denominacion_autorizada`.

## Errores conocidos
- Sesión expirada: volver a iniciar sesión y retomar en el paso 2 con los mismos datos.
- Denominación similar a otra existente: el sistema la rechaza; pasar a la siguiente.

_Última verificación: pendiente. Contribuye con capturas del flujo actual._
