# pyme-agentica-mx

**De la idea a una empresa que factura, con agentes, al menor costo.**

Proyecto open source para constituir una **Sociedad por Acciones Simplificada (SAS)** en México y dejarla
emitiendo CFDI. Los agentes preparan cada trámite y la persona solo interviene donde la ley o la seguridad
lo exigen: firmar con su e.firma, resolver captchas, pagar y, cuando no hay alternativa, presentarse en persona.

> No es asesoría legal ni fiscal. Prepara trámites que tú revisas, firmas y presentas. Consulta a un contador.

## Qué incluye (v0.1)
- **Expediente único** (`schemas/expediente.schema.json`): cada dato se captura una sola vez.
- **Validador** que dice exactamente qué falta, incluidas las reglas de la SAS: solo personas físicas,
  sin control de otras sociedades, límite de ingresos y vigencia de la e.firma.
- **Pipeline con estado persistente** y reanudable (`requisitos/pipeline-sas.yaml`).
- **Búsqueda de marcas en Marcanet 2.0** del IMPI: antecedentes y semejanza fonética (antes MARCia), con semáforo.
- **Requisitos 2027 versionados con fuente**, incluida la reforma fiscal publicada el 13 de noviembre de 2026 (`requisitos/2027.yaml`).
- **Playbooks** por trámite para un agente de navegador (`playbooks/`).
- **Calendario de obligaciones** `.ics`: informe anual SAS, declaraciones, e.firma y dominios.

**Fuera de alcance de la base:** COFEPRIS y giros regulados; socios personas morales o extranjeros.

## Empezar
```bash
git clone https://github.com/Nuclear-Ice-Breaker/pyme-agentica-mx
cd pyme-agentica-mx
uv sync
uv run pyme init ../mi-empresa          # crea expediente.json + estado.json FUERA del repo
uv run pyme validar ../mi-empresa/expediente.json
uv run pyme marcas buscar "mi marca" --clases 42,35 --fonetica
uv run pyme estado ../mi-empresa/estado.json
uv run pyme requisitos                  # lo que aún está por confirmar
```

Con un agente (por ejemplo Claude Code + Claude in Chrome): abre el repo, pídele que siga `AGENTS.md`
y que ejecute el siguiente paso listo de tu `estado.json`.

## Documentación
- [Arquitectura y pipeline](docs/arquitectura.md)
- [Reforma fiscal 2027 para una SAS nueva](docs/reforma-fiscal-2027.md)
- [Búsqueda de marcas: Marcanet 2.0](docs/marcas.md)
- [Reglas para agentes](AGENTS.md) · [Cómo contribuir](CONTRIBUTING.md)

## Licencia
MIT
