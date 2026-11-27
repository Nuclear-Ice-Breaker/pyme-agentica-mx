"""CLI `pyme`: herramienta del orquestador (humano o agente).

    pyme init <carpeta>                       crea expediente + estado a partir del ejemplo
    pyme validar <expediente.json>            valida y lista lo que falta preguntar (una sola vez)
    pyme estado <estado.json>                 muestra el pipeline y los pasos listos
    pyme paso <estado.json> <id> <estado>     registra avance con folio/evidencia
    pyme marcas buscar <texto> [--clases 42,35] [--fonetica] [--json]
    pyme recordatorios <expediente.json> -o obligaciones.ics
    pyme requisitos                           muestra requisitos vigentes y lo que falta confirmar
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import datos, expediente, pipeline, recordatorios
from .marcas import Marcanet2
from .marcas.marcanet2 import evaluar

ICONO = {"pendiente": "·", "en_curso": "▶", "esperando_persona": "✋", "bloqueado": "✖", "hecho": "✔", "omitido": "–"}


def _init(a: argparse.Namespace) -> int:
    dest = Path(a.carpeta)
    dest.mkdir(parents=True, exist_ok=True)
    exp = dest / "expediente.json"
    if exp.exists() and not a.forzar:
        print(f"Ya existe {exp}. Usa --forzar para sobrescribir.", file=sys.stderr)
        return 1
    shutil.copy(datos.ruta("ejemplos", "expediente.ejemplo.json"), exp)
    pipeline.Estado(dest / "estado.json").guardar()
    (dest / "evidencia").mkdir(exist_ok=True)
    print(f"Listo: {exp}\nEdita el expediente con tus datos reales. Esta carpeta NO debe subirse a git.")
    return 0


def _validar(a: argparse.Namespace) -> int:
    r = expediente.validar(expediente.cargar(a.expediente))
    if a.json:
        print(json.dumps([h.__dict__ for h in r.hallazgos], ensure_ascii=False, indent=2))
        return 0 if r.ok else 1
    for nivel, titulo in (("error", "Errores (bloquean)"), ("faltante", "Falta preguntar (una sola vez)"), ("aviso", "Avisos")):
        hs = [h for h in r.hallazgos if h.nivel == nivel]
        if hs:
            print(f"\n{titulo}:")
            for h in hs:
                print(f"  - [{h.campo}] {h.mensaje}")
    if not r.hallazgos:
        print("Expediente completo y válido.")
    return 0 if r.ok else 1


def _estado(a: argparse.Namespace) -> int:
    e = pipeline.Estado(a.estado)
    if not Path(a.estado).exists():
        e.guardar()
    for p in e.pasos.values():
        st = e.estado_de(p.id)
        quien = "agente" if p.intervencion == ["ninguna"] else "tú: " + ", ".join(p.intervencion)
        print(f" {ICONO[st]} {p.id:<16} {st:<18} {p.nombre}  [{quien}]")
    sig = e.siguientes()
    print("\nListos para ejecutar:", ", ".join(p.id for p in sig) or "ninguno")
    return 0


def _paso(a: argparse.Namespace) -> int:
    e = pipeline.Estado(a.estado)
    try:
        e.actualizar(a.id, a.nuevo, motivo=a.motivo, folio=a.folio, evidencia=a.evidencia)
    except (KeyError, ValueError) as ex:
        print(ex, file=sys.stderr)
        return 1
    e.guardar()
    print(f"{a.id} → {a.nuevo}")
    return 0


def _marcas(a: argparse.Namespace) -> int:
    clases = [int(c) for c in a.clases.split(",")] if a.clases else []
    with Marcanet2(pausa=a.pausa) as m:
        total, exactas = m.buscar_denominacion(a.texto, clases)
        fon: list = []
        if a.fonetica:
            if not clases:
                print("La búsqueda fonética requiere --clases.", file=sys.stderr)
                return 2
            _, fon = m.buscar_fonetica(a.texto, clases, umbral=a.umbral, detallar=a.detallar)
    ev = evaluar(a.texto, exactas, fon)
    if a.json:
        print(json.dumps({"evaluacion": ev, "antecedentes_total": total,
                          "antecedentes": [x.to_dict() for x in exactas],
                          "foneticas": [x.to_dict() for x in fon[: a.max]]}, ensure_ascii=False, indent=2))
        return 0
    print(f"\n{a.texto!r} en clases {clases or 'todas'} → semáforo {ev['semaforo'].upper()}: {ev['mensaje']}")
    print(f"\nAntecedentes que contienen el término ({total}):")
    for x in exactas[: a.max]:
        print(f"  - {x.denominacion}  | clase {x.clases} | {x.tipo_solicitud} | exp {x.expediente} | {_est(x)}")
    if fon:
        print(f"\nSimilitud fonética (top {a.max}):")
        for x in fon[: a.max]:
            tit = f" | {x.titulares[0][:40]}" if x.titulares else ""
            print(f"  - {x.score:5.1f}  {x.denominacion}  | clase {x.clases} | exp {x.expediente} | {_est(x)}{tit}")
    print("\nOrientativo: no sustituye el examen del IMPI.")
    return 0


ESTATUS = {"vigente": "VIGENTE", "vencida": "vencida", "en_tramite": "EN TRÁMITE",
           "inactiva_probable": "sin registro (probable negada/abandonada)", "sin_dato": "sin dato"}


def _est(x) -> str:
    e = ESTATUS[x.estatus]
    if x.estatus in ("vigente", "vencida") and x.vigencia:
        e += f" ({x.vigencia[:10]})"
    if x.score is not None and not x.detalle_consultado:
        e += " [sin detalle]"
    return e


def _recordatorios(a: argparse.Namespace) -> int:
    evs = recordatorios.eventos(expediente.cargar(a.expediente))
    Path(a.o).write_text(recordatorios.a_ics(evs), encoding="utf-8")
    print(f"{len(evs)} eventos → {a.o}")
    return 0


def _requisitos(a: argparse.Namespace) -> int:
    req = datos.requisitos(a.version)
    print(f"Requisitos {req['version']} (aplican desde {req['aplica_desde']}, revisados {req['ultima_revision']})")
    pend: list[str] = [f"{p['id']}: {p['descripcion'].strip()}" for p in req.get("pendientes_globales", [])]

    def walk(n, path=""):
        if isinstance(n, dict):
            if n.get("estado") == "por_confirmar" or n.get("modalidad") == "por_confirmar":
                pend.append(f"{path}: {n.get('nota') or n.get('descripcion') or 'por confirmar'}".strip())
            for k, v in n.items():
                walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(n, list):
            for i, v in enumerate(n):
                walk(v, f"{path}[{i}]")

    walk(req)
    print(f"\nPor confirmar ({len(pend)}):")
    for p in pend:
        print("  - " + " ".join(p.split()))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pyme", description="Constituye una SAS facturable con agentes.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init"); s.add_argument("carpeta"); s.add_argument("--forzar", action="store_true"); s.set_defaults(f=_init)
    s = sub.add_parser("validar"); s.add_argument("expediente"); s.add_argument("--json", action="store_true"); s.set_defaults(f=_validar)
    s = sub.add_parser("estado"); s.add_argument("estado"); s.set_defaults(f=_estado)
    s = sub.add_parser("paso"); s.add_argument("estado"); s.add_argument("id"); s.add_argument("nuevo", choices=pipeline.ESTADOS)
    s.add_argument("--motivo"); s.add_argument("--folio"); s.add_argument("--evidencia"); s.set_defaults(f=_paso)

    m = sub.add_parser("marcas").add_subparsers(dest="sub", required=True)
    s = m.add_parser("buscar"); s.add_argument("texto"); s.add_argument("--clases", default="")
    s.add_argument("--fonetica", action="store_true"); s.add_argument("--umbral", type=int, default=75)
    s.add_argument("--max", type=int, default=15); s.add_argument("--pausa", type=float, default=1.0)
    s.add_argument("--detallar", type=int, default=15, help="cuántas coincidencias fonéticas completar con su estatus (0 = ninguna)")
    s.add_argument("--json", action="store_true"); s.set_defaults(f=_marcas)

    s = sub.add_parser("recordatorios"); s.add_argument("expediente"); s.add_argument("-o", default="obligaciones.ics"); s.set_defaults(f=_recordatorios)
    s = sub.add_parser("requisitos"); s.add_argument("--version", default="2027"); s.set_defaults(f=_requisitos)

    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    raise SystemExit(main())
