import json
from pathlib import Path

import httpx
import pytest

from pyme_agentica.marcas.marcanet2 import (Coincidencia, Marcanet2, MarcanetError, aplicar_detalle,
                                            evaluar, parse_respuesta)

FIX = Path(__file__).parent / "fixtures"


def _mock_client(captura):
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/antiforgery/token"):
            return httpx.Response(200, headers={"set-cookie": "XSRF-TOKEN=tok123; Path=/"})
        captura.append((req.url.path, req.headers.get("x-xsrf-token"), json.loads(req.content)))
        if req.url.path.endswith("/Expediente"):
            nombre = "expediente_detalle.json"
        else:
            nombre = "fonetica.json" if req.url.path.endswith("/phonetic") else "simple.json"
        return httpx.Response(200, json=json.loads((FIX / nombre).read_text()))
    return httpx.Client(base_url="https://marcanet2.impi.gob.mx", transport=httpx.MockTransport(handler))


def test_parse_y_titulares():
    total, res = parse_respuesta(json.loads((FIX / "simple.json").read_text()))
    assert total == 3
    assert res[1].titulares == ["OTRO TITULAR"]  # el apoderado no se cuenta como titular
    assert res[1].vigente is False and res[2].vigente is True and res[0].vigente is None


def test_error_de_api():
    with pytest.raises(MarcanetError):
        parse_respuesta({"Result": {"Status": False, "Error": "x"}})


def test_peticion_simple_con_clases_y_token():
    cap = []
    with Marcanet2(pausa=0, client=_mock_client(cap)) as m:
        m.buscar_denominacion("ejemplo", [42, 35])
    ruta, token, body = cap[0]
    assert ruta == "/ApiBusquedaMarcas/api/search/simple"
    assert token == "tok123"
    grupos = body["FilterGroup"]["SubGroups"]
    assert grupos[0]["Conditions"][0] == {"Field": "NOM_DENOMINACION", "Operator": 0, "Value": "ejemplo"}
    assert [c["Value"] for c in grupos[1]["Conditions"]] == ["42", "35"]


def test_fonetica_requiere_clase_y_ordena():
    cap = []
    with Marcanet2(pausa=0, client=_mock_client(cap)) as m:
        with pytest.raises(ValueError):
            m.buscar_fonetica("ejemplo", [])
        _, res = m.buscar_fonetica("ejemplo", [42])
    assert cap[0][2]["ClaseNiza"] == ["42"]
    assert [x.score for x in res] == [93.1, 80.0]
    # cada coincidencia fonética se completa con el detalle del expediente
    assert [c[0] for c in cap[1:]] == ["/ApiBusquedaMarcas/api/Expediente"] * 2
    assert cap[1][2] == {"Type": 1, "Year": 1985, "Expediente": 2000001}
    assert res[0].estatus == "vigente" and res[0].titulares == ["TITULAR FICTICIO B.V."]


def test_detallar_cero_no_consulta_expedientes():
    cap = []
    with Marcanet2(pausa=0, client=_mock_client(cap)) as m:
        _, res = m.buscar_fonetica("ejemplo", [42], detallar=0)
    assert len(cap) == 1 and res[0].estatus == "sin_dato" and not res[0].detalle_consultado


def _c(**kw):
    base = dict(denominacion="X", clases="42", tipo_solicitud="", tipo_marca="", expediente=1, anio=1985,
                id_tipo=1, registro=None, titulares=[], fecha_presentacion=None, fecha_registro=None,
                vigencia=None, score=92.0, origen="")
    base.update(kw)
    return Coincidencia(**base)


def test_estatus():
    assert _c(vigencia="2099-01-01").estatus == "vigente"
    assert _c(vigencia="2000-01-01").estatus == "vencida"
    assert _c(fecha_presentacion="2010-01-01").estatus == "inactiva_probable"
    assert _c(fecha_presentacion="2099-01-01").estatus == "en_tramite"
    assert _c().estatus == "sin_dato"


def test_detalle_descarta_datos_de_contacto():
    c = aplicar_detalle(_c(), json.loads((FIX / "expediente_detalle.json").read_text())["Data"])
    texto = json.dumps(c.to_dict())
    assert "5500000000" not in texto and "example.com" not in texto
    assert c.registro == 1807596 and c.estatus == "vigente"


def test_semaforo_ignora_vencidas_e_inactivas():
    vencida = _c(denominacion="ZYNTO", score=95.8, vigencia="2022-09-27")
    inactiva = _c(denominacion="SINTO", score=93.4, fecha_presentacion="2011-06-17")
    assert evaluar("zynthom", [], [vencida, inactiva])["semaforo"] == "verde"
    viva = _c(denominacion="SYNTHON", score=87.6, vigencia="2099-01-01")
    ev = evaluar("zynthom", [], [vencida, viva])
    assert ev["semaforo"] == "amarillo" and ev["foneticas_medias"] == 1
    assert ev["riesgos"][0]["denominacion"] == "SYNTHON"


def test_semaforo():
    _, ex = parse_respuesta(json.loads((FIX / "simple.json").read_text()))
    _, fon = parse_respuesta(json.loads((FIX / "fonetica.json").read_text()))
    assert evaluar("ejemplo", ex, fon)["semaforo"] == "rojo"  # ÉJEMPLO vigente = idéntica sin acentos
    assert evaluar("ejemplo", ex[:2], fon)["semaforo"] == "amarillo"
    assert evaluar("zzz", [], [])["semaforo"] == "verde"


@pytest.mark.live
def test_live_marcanet():
    with Marcanet2() as m:
        total, _ = m.buscar_denominacion("coca cola", [32])
    assert total > 0
