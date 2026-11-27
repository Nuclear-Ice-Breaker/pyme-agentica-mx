"""Estado persistente del pipeline.

El estado vive en un archivo (estado.json), no en la memoria de un agente: si un agente
se interrumpe, otro retoma desde el último paso completado. Cada paso hecho deja evidencia.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import datos

ESTADOS = ("pendiente", "en_curso", "esperando_persona", "bloqueado", "hecho", "omitido")


@dataclass
class Paso:
    id: str
    nombre: str
    depende_de: list[str]
    intervencion: list[str]
    automatizable: str
    portal: str | None
    salida: str
    nota: str | None = None
    plazo: str | None = None


def definicion() -> list[Paso]:
    campos = Paso.__dataclass_fields__
    return [Paso(**{k: v for k, v in p.items() if k in campos}) for p in datos.pipeline()["pasos"]]


class Estado:
    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)
        self.pasos = {p.id: p for p in definicion()}
        if self.ruta.exists():
            self.data: dict[str, Any] = json.loads(self.ruta.read_text(encoding="utf-8"))
        else:
            self.data = {"version": 1, "pasos": {}}
        for pid in self.pasos:
            self.data["pasos"].setdefault(pid, {"estado": "pendiente", "evidencia": [], "historial": []})

    def guardar(self) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.ruta)

    def estado_de(self, pid: str) -> str:
        return self.data["pasos"][pid]["estado"]

    def actualizar(self, pid: str, estado: str, *, motivo: str | None = None,
                   folio: str | None = None, evidencia: str | None = None) -> None:
        if pid not in self.pasos:
            raise KeyError(f"Paso desconocido: {pid}. Pasos: {', '.join(self.pasos)}")
        if estado not in ESTADOS:
            raise ValueError(f"Estado inválido: {estado}. Usa uno de {ESTADOS}")
        if estado in ("en_curso", "hecho"):
            faltan = [d for d in self.pasos[pid].depende_de if self.estado_de(d) not in ("hecho", "omitido")]
            if faltan:
                raise ValueError(f"'{pid}' depende de pasos no terminados: {', '.join(faltan)}")
        reg = self.data["pasos"][pid]
        reg["historial"].append({"de": reg["estado"], "a": estado, "motivo": motivo,
                                 "cuando": datetime.now().isoformat(timespec="seconds")})
        reg["estado"] = estado
        if motivo:
            reg["motivo"] = motivo
        if folio:
            reg["folio"] = folio
        if evidencia:
            reg["evidencia"].append(evidencia)

    def siguientes(self) -> list[Paso]:
        """Pasos listos para ejecutarse: pendientes con todas sus dependencias terminadas."""
        listos = []
        for p in self.pasos.values():
            if self.estado_de(p.id) != "pendiente":
                continue
            if all(self.estado_de(d) in ("hecho", "omitido") for d in p.depende_de):
                listos.append(p)
        return listos

    def intervenciones_pendientes(self) -> list[tuple[Paso, list[str]]]:
        return [(p, p.intervencion) for p in self.pasos.values()
                if self.estado_de(p.id) not in ("hecho", "omitido") and p.intervencion != ["ninguna"]]
