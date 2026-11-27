# Paso: busqueda-marca

**Objetivo:** elegir una denominación que, además de estar disponible como razón social,
tenga posibilidades de registrarse como marca. Se hace **antes** de pedir la denominación,
porque cambiar de nombre después cuesta más.
**Automatizable:** total. **Intervención:** ninguna (la persona solo elige entre candidatas).

## Qué hace el agente
Para cada `empresa.denominaciones[*]` y también para `marca.signo`:

```bash
pyme marcas buscar "<denominación>" --clases <marca.clases_niza> --fonetica --json
```

- Antecedentes (búsqueda simple de Marcanet 2.0): marcas que contienen el término.
- Semejanza fonética (antes MARCia): marcas que suenan parecido, con su score.
- Estatus de cada coincidencia (vigente, vencida, en trámite, probable negada/abandonada), consultado en el expediente.
  Las vencidas e inactivas no pesan en el semáforo.
- Semáforo orientativo: rojo (idéntica vigente o en trámite), amarillo (parecidas vigentes), verde.
- Revisa `evaluacion.riesgos`: si el titular está en el mismo giro (mismas clases y productos), el riesgo es mayor.

Ordena las candidatas por semáforo y se las presenta a la persona.

## Notas
- Fuente: https://marcanet2.impi.gob.mx/. El Marcanet anterior y MARCia dejan de operar el 2026-12-31.
- La búsqueda figurativa (por logotipo) existe en Marcanet 2.0 (`/search/figurative`), pero el CLI aún no la implementa (es un buen primer PR).
- El resultado es orientativo. El IMPI hace su propio examen de forma y fondo.

_Última verificación: 2026-11-26 (API probada en vivo)_
