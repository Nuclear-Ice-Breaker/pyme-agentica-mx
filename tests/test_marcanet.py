import json
from pathlib import Path

import httpx
import pytest

from pyme_agentica.marcas.marcanet2 import Marcanet2, MarcanetError, evaluar, parse_respuesta

FIX = Path(__file__).parent / "fixtures"


def _mock_client(captura):
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/antiforgery/token"):
            return httpx.Response(200, headers={"set-cookie": "XSRF-TOKEN=tok123; Path=/"})
        captura.append((req.url.path, req.headers.get("x-xsrf-token"), json.loads(req.content)))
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
