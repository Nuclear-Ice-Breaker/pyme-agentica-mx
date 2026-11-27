"""Cliente de búsqueda de marcas en Marcanet 2.0 (IMPI).

Marcanet 2.0 (https://marcanet2.impi.gob.mx/, lanzado el 2026-11-17) integra el antiguo
Marcanet (antecedentes) y MARCia (semejanzas fonéticas y figurativas). El Marcanet anterior
y MARCia dejan de operar el 2026-12-31, por eso este cliente solo habla con Marcanet 2.0.

La API no está documentada públicamente: este cliente reproduce las mismas llamadas que hace
la página web (ver docs/marcas.md). Si el IMPI cambia algo, ese documento dice cómo
volver a descubrir las llamadas desde el navegador.

Uso responsable: consultas puntuales, con pausa entre peticiones. No descargues el acervo.
Los resultados se reducen a datos de la marca; se descartan teléfonos, correos y domicilios
de terceros que la API devuelve en el detalle.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from typing import Any, Iterable

import httpx

BASE = "https://marcanet2.impi.gob.mx"
API = "/ApiBusquedaMarcas/api"
TOKEN = "/ApiBusquedaMarcas/antiforgery/token"
UA = "pyme-agentica-mx/0.1 (+https://github.com/Nuclear-Ice-Breaker/pyme-agentica-mx)"

# Operadores del FilterGroup que usa la página
OP_IGUAL = 0       # coincidencia por texto
OP_SIMILAR = 6     # similitud de nombres (titular/apoderado/etc.)


class MarcanetError(RuntimeError):
    pass


@dataclass
class Coincidencia:
    denominacion: str
    clases: str
    tipo_solicitud: str
    tipo_marca: str
    expediente: int
    anio: int
    id_tipo: int
    registro: int | None
    titulares: list[str]
    fecha_presentacion: str | None
    fecha_registro: str | None
    vigencia: str | None
    score: float | None  # solo en búsqueda fonética (0-100)
    origen: str

    @property
    def vigente(self) -> bool | None:
        """True si tiene vigencia futura, False si venció, None si está en trámite o sin dato."""
        if not self.vigencia:
            return None
        return self.vigencia[:10] >= time.strftime("%Y-%m-%d")

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["vigente"] = self.vigente
        return d


def _parse(item: dict[str, Any]) -> Coincidencia:
    g = item.get("DatosGenerales") or {}
    titulares = [i.get("NombreInteresado", "") for i in item.get("Interesado") or []
                 if (i.get("RelacionDescripcion") or "").upper() == "TITULAR"]
    return Coincidencia(
        denominacion=(g.get("Denominacion") or (item.get("SignoDistintivo") or {}).get("Denominacion") or "").strip(),
        clases=str(g.get("TxtClases") or ""),
        tipo_solicitud=g.get("TipoSolicitud") or "",
        tipo_marca=g.get("TipoMarca") or "",
        expediente=g.get("Expediente"),
        anio=g.get("AnoSolicitud"),
        id_tipo=g.get("IdTipoSolicitud"),
        registro=g.get("Registro"),
        titulares=titulares,
        fecha_presentacion=g.get("FechaRecepcion"),
        fecha_registro=g.get("FechaRegistro"),
        vigencia=g.get("FechaVigencia"),
        score=(item.get("Coincidencia") or {}).get("Score"),
        origen=g.get("Origen") or "",
    )


def parse_respuesta(data: dict[str, Any]) -> tuple[int, list[Coincidencia]]:
    res = data.get("Result") or {}
    if not res.get("Status"):
        raise MarcanetError(res.get("Error") or "Marcanet respondió sin éxito")
    d = data.get("Data") or {}
    return d.get("TotalRecords", 0), [_parse(x) for x in d.get("Results") or []]


class Marcanet2:
    def __init__(self, base: str = BASE, pausa: float = 1.0, timeout: float = 60.0,
                 client: httpx.Client | None = None):
        self.c = client or httpx.Client(base_url=base, timeout=timeout,
                                        headers={"User-Agent": UA, "Accept": "application/json"})
        self.pausa = pausa
        self._token: str | None = None
        self._ultimo = 0.0

    def __enter__(self) -> "Marcanet2":
        return self

    def __exit__(self, *a: object) -> None:
        self.c.close()

    def _espera(self) -> None:
        falta = self.pausa - (time.monotonic() - self._ultimo)
        if falta > 0:
            time.sleep(falta)
        self._ultimo = time.monotonic()

    def _post(self, ruta: str, body: dict[str, Any]) -> dict[str, Any]:
        if self._token is None:
            self._espera()
            self.c.get(TOKEN).raise_for_status()
            self._token = self.c.cookies.get("XSRF-TOKEN") or ""
        self._espera()
        r = self.c.post(f"{API}{ruta}", json=body, headers={"X-XSRF-TOKEN": self._token})
        if r.status_code in (400, 401, 403) and self._token is not None:
            self._token = None  # token expirado: renovar una vez
            return self._post(ruta, body)
        r.raise_for_status()
        return r.json()

    def buscar_denominacion(self, texto: str, clases: Iterable[int] = (), *,
                            exacta: bool = False, pagina: int = 1, por_pagina: int = 50) -> tuple[int, list[Coincidencia]]:
        """Búsqueda simple (antecedentes) por denominación, opcionalmente filtrada por clases de Niza."""
        if len(texto.strip()) < 3:
            raise ValueError("Marcanet requiere al menos 3 caracteres")
        grupos = [{"GroupOperator": 1, "SubGroups": [],
                   "Conditions": [{"Field": "NOM_DENOMINACION", "Operator": OP_IGUAL, "Value": texto.strip()}]}]
        clases = [int(c) for c in clases]
        if clases:
            grupos.append({"GroupOperator": 1, "SubGroups": [],
                           "Conditions": [{"Field": "COD_CLASE", "Operator": OP_IGUAL, "Value": str(c)} for c in clases]})
        body = {"UseNameSimilarity": False,
                "FilterGroup": {"SubGroups": grupos, "GroupOperator": 0, "Conditions": []},
                "OrderBy": None, "NumeroPagina": pagina, "LargoPagina": por_pagina}
        total, res = parse_respuesta(self._post("/search/simple", body))
        if exacta:
            objetivo = _norm(texto)
            res = [x for x in res if _norm(x.denominacion) == objetivo]
        return total, res

    def buscar_fonetica(self, texto: str, clases: Iterable[int], umbral: int = 75) -> tuple[int, list[Coincidencia]]:
        """Búsqueda por similitud fonética (antes MARCia). Requiere al menos una clase."""
        clases = [str(int(c)) for c in clases]
        if not clases:
            raise ValueError("La búsqueda fonética de Marcanet 2.0 requiere al menos una clase de Niza")
        body = {"NomDenominacion": texto.strip(), "Umbral": umbral, "Ids": None,
                "CodigosViena": None, "ClaseNiza": clases}
        total, res = parse_respuesta(self._post("/search/phonetic", body))
        res.sort(key=lambda x: x.score or 0, reverse=True)
        return total, res


def _norm(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return " ".join(s.upper().split())


def evaluar(denominacion: str, exactas: list[Coincidencia], foneticas: list[Coincidencia],
            umbral_alto: float = 90.0) -> dict[str, Any]:
    """Semáforo orientativo. No sustituye el examen del IMPI ni la opinión de un especialista."""
    objetivo = _norm(denominacion)
    identicas = [x for x in exactas if _norm(x.denominacion) == objetivo and x.vigente is not False]
    contiene = [x for x in exactas if objetivo in _norm(x.denominacion) and x not in identicas and x.vigente is not False]
    cercanas = [x for x in foneticas if (x.score or 0) >= umbral_alto and x.vigente is not False]
    if identicas:
        nivel, msg = "rojo", "Existe una marca idéntica no vencida en las clases buscadas."
    elif cercanas or contiene:
        nivel, msg = "amarillo", "Hay marcas parecidas (fonéticas o que contienen el término). Revisión humana recomendada."
    else:
        nivel, msg = "verde", "Sin coincidencias relevantes en las clases buscadas. No garantiza el registro."
    return {"denominacion": denominacion, "semaforo": nivel, "mensaje": msg,
            "identicas": len(identicas), "contienen": len(contiene), "foneticas_altas": len(cercanas)}
