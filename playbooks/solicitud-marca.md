# Paso: solicitud-marca

**Objetivo:** presentar la solicitud de registro de marca a nombre de la sociedad.
**Portal:** Marca en Línea del IMPI. **Intervención:** firma con e.firma + pago de derechos.

## Datos del expediente
`marca.signo`, `marca.tipo`, `marca.clases_niza`, `marca.titular`, `empresa.rfc`, `empresa.domicilio_fiscal`.

## Flujo (verificar en vivo)
1. Revisar el reporte de `busqueda-marca`. Si el semáforo es rojo, **no continuar** sin decisión explícita de la persona.
2. Elegir productos/servicios de la lista oficial de cada clase (el clasificador de Marcanet 2.0 ayuda).
   Una solicitud por clase: cada una paga derechos por separado.
3. Generar el pago de derechos (hoja de ayuda / e5cinco). **La persona paga.**
4. Firmar con e.firma (la de la sociedad si el titular es la sociedad).
5. Guardar acuse con número de expediente en `evidencia/` y darle seguimiento en Marcanet 2.0 por expediente.

_Última verificación: pendiente._
