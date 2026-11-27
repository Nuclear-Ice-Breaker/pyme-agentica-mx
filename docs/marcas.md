# Búsqueda de marcas: Marcanet 2.0 (antes Marcanet + MARCia)

El 17 de noviembre de 2026 el IMPI lanzó **Marcanet 2.0** (https://marcanet2.impi.gob.mx/), que integra:
- **Antecedentes** (el antiguo Marcanet): búsqueda por denominación, titular, expediente, registro, etc.
- **Semejanzas** (la antigua MARCia): búsqueda **fonética** y **figurativa** (por imagen).
- **Clasificador** de Niza.

El Marcanet anterior (`acervomarcas.impi.gob.mx:8181/marcanet`) y MARCia (`marcia.impi.gob.mx`)
**dejan de estar disponibles el 31 de diciembre de 2026**, así que este proyecto solo integra Marcanet 2.0.

## Cómo funciona la API (descubierta el 2026-11-26)
La página es una SPA de Angular que llama a una API REST en el mismo dominio. No requiere login ni captcha
para buscar. Usa protección antiforgery de ASP.NET Core:

1. `GET /ApiBusquedaMarcas/antiforgery/token` → deja la cookie `XSRF-TOKEN`.
2. Cada `POST` lleva el header `X-XSRF-TOKEN: <valor de la cookie>`.

| Endpoint | Uso | Cuerpo |
|---|---|---|
| `POST /ApiBusquedaMarcas/api/search/simple` | Antecedentes | `{UseNameSimilarity, FilterGroup:{SubGroups:[{GroupOperator:1, Conditions:[{Field:"NOM_DENOMINACION", Operator:0, Value:"texto"}]}, {GroupOperator:1, Conditions:[{Field:"COD_CLASE", Operator:0, Value:"42"}, ...]}], GroupOperator:0, Conditions:[]}, OrderBy:null, NumeroPagina:1, LargoPagina:50}` |
| `POST /ApiBusquedaMarcas/api/search/phonetic` | Semejanza fonética | `{NomDenominacion:"texto", Umbral:75, Ids:null, CodigosViena:null, ClaseNiza:["42","35"]}` (al menos una clase) |
| `POST /ApiBusquedaMarcas/api/search/figurative` | Semejanza por imagen | `{file:<base64>, ignore_quality:1, datasets:"MXS", classes:"42,35", search_id:null, results_per_page:50, page:1}` |
| `POST /ApiBusquedaMarcas/api/search/advanced-unified` | Búsqueda avanzada | (no implementada) |
| `GET /ApiBusquedaMarcas/api/search-config/simple-fields` | Campos disponibles | – |
| `POST /ApiBusquedaMarcas/api/Expediente` | Detalle | `{Type, Year, Expediente}` |
| `GET /ApiBusquedaMarcas/api/Logo?Type=&Year=&Number=` | Logotipo | – |

Campos de búsqueda simple disponibles: `EXPEDIENTE`, `REGISTRO`, `REGISTRO_INT`, `NOM_DENOMINACION`,
`DESCRIPCION_MARCA`, `PRODUCTO`, `COD_VIENA`, `NOMBRE_TITULAR`, `DOMICILIO_TITULAR`, `NOMBRE_APODERADO`, entre otros.
`Operator: 6` activa la similitud de nombres en campos de personas (titular, apoderado, etc.).

Respuesta: `{Result:{Status, Error}, Data:{TotalRecords, TotalPages, Results:[{DatosGenerales:{Denominacion,
TxtClases, TipoSolicitud, TipoMarca, Expediente, AnoSolicitud, Registro, FechaRecepcion, FechaRegistro,
FechaVigencia}, Interesado:[{NombreInteresado, RelacionDescripcion}], Coincidencia:{Score}}]}}`.

## Estatus de cada coincidencia
La respuesta fonética **no trae vigencia ni registro**. Por eso el cliente consulta `POST /api/Expediente`
para las 15 coincidencias con mayor score (`--detallar N`; `0` lo desactiva) y clasifica cada una:

| Estatus | Regla | ¿Cuenta para el semáforo? |
|---|---|---|
| `vigente` | Tiene fecha de vigencia futura | Sí |
| `vencida` | Fecha de vigencia pasada | No |
| `en_tramite` | Sin registro, presentada hace menos de 3 años | Sí |
| `inactiva_probable` | Sin registro, presentada hace más de 3 años (casi siempre negada o abandonada) | No |
| `sin_dato` | No se pudo determinar | Sí (por precaución) |

Semáforo: **rojo** si hay una idéntica que cuenta; **amarillo** si hay una fonética ≥ 90 o una que contiene
el término; **amarillo** también si hay una fonética entre 85 y 90 que cuenta; **verde** en otro caso. La salida JSON
incluye la lista `riesgos` con titular, clases y vigencia de cada marca que pesó en la decisión.

## Si deja de funcionar
1. Abre https://marcanet2.impi.gob.mx/ en un navegador con DevTools → Red.
2. Haz la búsqueda equivalente desde la interfaz.
3. Copia la nueva ruta y cuerpo, actualiza `src/pyme_agentica/marcas/marcanet2.py` y esta tabla.
4. Corre `uv run pytest -m live` y abre un PR.

## Uso responsable
- Consultas puntuales con pausa entre peticiones (1 s por defecto). No descargues el acervo.
- El detalle de expediente incluye teléfonos, correos y domicilios de titulares. El cliente **no** los
  guarda ni los muestra: solo nombre del titular y datos de la marca.
- Una búsqueda sin coincidencias **no garantiza** el registro. El IMPI hace su propio examen.
