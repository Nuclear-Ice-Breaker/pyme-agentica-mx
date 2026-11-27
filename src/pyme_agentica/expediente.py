"""Expediente único: carga, validación de esquema y reglas de negocio de la SAS.

Regla de oro: si un dato ya está en el expediente, ningún agente se lo vuelve a pedir
a la persona. `faltantes()` devuelve exactamente lo que el orquestador debe preguntar, una vez.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from . import datos

_PROHIBIDOS = (".key", ".cer", "contrasena", "contraseña", "password")


@dataclass
class Hallazgo:
    nivel: str  # "error" bloquea, "faltante" se pregunta, "aviso" informa
    campo: str
    mensaje: str


@dataclass
class Resultado:
    hallazgos: list[Hallazgo] = field(default_factory=list)

    @property
    def errores(self) -> list[Hallazgo]:
        return [h for h in self.hallazgos if h.nivel == "error"]

    @property
    def faltantes(self) -> list[Hallazgo]:
        return [h for h in self.hallazgos if h.nivel == "faltante"]

    @property
    def ok(self) -> bool:
        return not self.errores


def cargar(ruta: str | Path) -> dict[str, Any]:
    with Path(ruta).open(encoding="utf-8") as f:
        return json.load(f)


def _esquema() -> dict[str, Any]:
    with datos.ruta("schemas", "expediente.schema.json").open(encoding="utf-8") as f:
        return json.load(f)


def validar(exp: dict[str, Any], hoy: date | None = None) -> Resultado:
    hoy = hoy or date.today()
    r = Resultado()

    texto = json.dumps(exp, ensure_ascii=False).lower()
    for p in _PROHIBIDOS:
        if p in texto:
            r.hallazgos.append(Hallazgo("error", "*", f"El expediente contiene '{p}'. Nunca guardes archivos ni contraseñas de e.firma aquí."))

    for e in Draft202012Validator(_esquema()).iter_errors(exp):
        campo = "/".join(str(p) for p in e.absolute_path) or "(raíz)"
        if e.validator == "required":
            # Campo obligatorio ausente: se pregunta, no es un error de formato.
            for nombre in e.validator_value:
                if isinstance(e.instance, dict) and nombre not in e.instance:
                    ruta = f"{campo}/{nombre}" if campo != "(raíz)" else nombre
                    r.hallazgos.append(Hallazgo("faltante", ruta, _pregunta(ruta)))
        elif _vacio(e.instance):
            r.hallazgos.append(Hallazgo("faltante", campo, _pregunta(campo)))
        else:
            r.hallazgos.append(Hallazgo("error", campo, e.message))
    if r.errores:
        return r
    if any(h.campo in ("accionistas", "empresa") for h in r.faltantes):
        return r  # sin estructura mínima no se pueden revisar reglas de negocio

    req = datos.requisitos(exp.get("requisitos", "2027"))
    accionistas = exp["accionistas"]

    total = sum(a.get("porcentaje") or 0 for a in accionistas)
    if abs(total - 100) > 0.01:
        r.hallazgos.append(Hallazgo("error", "accionistas", f"Los porcentajes suman {total}, deben sumar 100."))

    for i, a in enumerate(accionistas):
        base = f"accionistas/{i}"
        quien = a.get("nombre") or f"el accionista {i + 1}"
        if a.get("controla_otra_sociedad"):
            r.hallazgos.append(Hallazgo("error", base, f"{quien} controla otra sociedad mercantil: no puede ser accionista de una SAS (LGSM art. 260)."))
        elif "controla_otra_sociedad" not in a:
            r.hallazgos.append(Hallazgo("faltante", f"{base}/controla_otra_sociedad", f"¿{quien} es accionista con control de otra sociedad mercantil?"))
        vig = (a.get("efirma") or {}).get("vigente_hasta")
        if not vig:
            r.hallazgos.append(Hallazgo("faltante", f"{base}/efirma/vigente_hasta", f"Fecha de vencimiento de la e.firma de {quien}."))
        else:
            dias = (date.fromisoformat(vig) - hoy).days
            if dias < 0:
                r.hallazgos.append(Hallazgo("error", f"{base}/efirma", f"La e.firma de {quien} venció el {vig}. Renuévala antes de empezar."))
            elif dias < 60:
                r.hallazgos.append(Hallazgo("aviso", f"{base}/efirma", f"La e.firma de {quien} vence en {dias} días; puede caducar a mitad del proceso."))
        for c in ("correo", "telefono", "domicilio"):
            if not a.get(c):
                r.hallazgos.append(Hallazgo("faltante", f"{base}/{c}", f"{_ETIQUETAS.get(c, c)} de {quien}."))

    curps = {a.get("curp") for a in accionistas if a.get("curp")}
    rep = exp.get("representante_legal")
    if not rep:
        r.hallazgos.append(Hallazgo("faltante", "representante_legal", "¿Qué accionista será el representante legal?"))
    elif curps and rep not in curps:
        r.hallazgos.append(Hallazgo("error", "representante_legal", "El representante legal debe ser uno de los accionistas (CURP)."))

    emp = exp["empresa"]
    if not emp.get("objeto_social"):
        r.hallazgos.append(Hallazgo("faltante", "empresa/objeto_social", "Cláusulas del objeto social."))
    if not emp.get("domicilio_fiscal"):
        r.hallazgos.append(Hallazgo("faltante", "empresa/domicilio_fiscal", "Domicilio fiscal de la sociedad."))
    acts = emp.get("actividades_sat") or []
    if not acts:
        r.hallazgos.append(Hallazgo("faltante", "empresa/actividades_sat", "Actividades económicas (catálogo SAT)."))
    elif abs(sum(x["porcentaje"] for x in acts) - 100) > 0.01:
        r.hallazgos.append(Hallazgo("error", "empresa/actividades_sat", "Los porcentajes de actividades deben sumar 100."))
    if any(not x.get("clave_sat") for x in acts):
        r.hallazgos.append(Hallazgo("aviso", "empresa/actividades_sat", "SCIAN no es el catálogo del SAT: confirma la actividad SAT equivalente al inscribir el RFC."))

    if emp.get("regimen_fiscal", "por_definir") == "por_definir":
        r.hallazgos.append(Hallazgo("faltante", "empresa/regimen_fiscal", "Régimen fiscal (RESICO PM o general): decídelo con tu contador."))

    ingresos = emp.get("ingresos_estimados_anuales_mxn")
    lim = _limite_sas(req)
    if ingresos and lim:
        if ingresos > lim:
            r.hallazgos.append(Hallazgo("error", "empresa/ingresos_estimados_anuales_mxn", f"Ingresos estimados ({ingresos:,.0f}) superan el límite de la SAS ({lim:,.2f}). Considera otro tipo de sociedad."))
        elif ingresos > 0.8 * lim:
            r.hallazgos.append(Hallazgo("aviso", "empresa/ingresos_estimados_anuales_mxn", f"Ingresos estimados por encima del 80% del límite SAS ({lim:,.2f})."))

    if not (exp.get("marca") or {}).get("clases_niza"):
        r.hallazgos.append(Hallazgo("aviso", "marca/clases_niza", "Sin clases de Niza: la búsqueda de marca se hará en todas las clases."))

    return r


_ETIQUETAS = {
    "nombre": "Nombre completo", "curp": "CURP", "rfc": "RFC", "porcentaje": "Porcentaje de acciones",
    "correo": "Correo", "telefono": "Teléfono", "domicilio": "Domicilio",
    "denominaciones": "Denominaciones candidatas (en orden de preferencia)",
    "accionistas": "Datos de los accionistas", "empresa": "Datos de la empresa",
}


def _vacio(v: Any) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and len(v) == 0)


def _pregunta(ruta: str) -> str:
    partes = ruta.split("/")
    etiqueta = _ETIQUETAS.get(partes[-1], partes[-1])
    if partes[0] == "accionistas" and len(partes) >= 3:
        return f"{etiqueta} del accionista {int(partes[1]) + 1}."
    return f"{etiqueta}."


def _limite_sas(req: dict[str, Any]) -> float | None:
    """Último límite de ingresos publicado (el más reciente con monto)."""
    limites = req["sociedad"]["limite_ingresos_anuales"]
    con_monto = [(anio, v["monto_mxn"]) for anio, v in limites.items() if v.get("monto_mxn")]
    return max(con_monto)[1] if con_monto else None
