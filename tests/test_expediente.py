import copy
from datetime import date

from pyme_agentica import datos, expediente

EJ = expediente.cargar(datos.ruta("ejemplos", "expediente.ejemplo.json"))
HOY = date(2026, 12, 1)


def test_ejemplo_es_valido_y_pide_faltantes():
    r = expediente.validar(EJ, hoy=HOY)
    assert r.ok, r.errores
    campos = {h.campo for h in r.faltantes}
    assert "empresa/domicilio_fiscal" in campos
    assert "empresa/regimen_fiscal" in campos


def test_bloquea_accionista_que_controla_otra_sociedad():
    e = copy.deepcopy(EJ)
    e["accionistas"][0]["controla_otra_sociedad"] = True
    assert not expediente.validar(e, hoy=HOY).ok


def test_bloquea_efirma_vencida_y_porcentajes():
    e = copy.deepcopy(EJ)
    e["accionistas"][0]["efirma"]["vigente_hasta"] = "2026-01-01"
    e["accionistas"][0]["porcentaje"] = 50
    msgs = " ".join(h.mensaje for h in expediente.validar(e, hoy=HOY).errores)
    assert "venció" in msgs and "suman 50" in msgs


def test_rechaza_secretos():
    e = copy.deepcopy(EJ)
    e["accionistas"][0]["telefono"] = "mi password es 123"
    assert not expediente.validar(e, hoy=HOY).ok


def test_limite_sas():
    e = copy.deepcopy(EJ)
    e["empresa"]["ingresos_estimados_anuales_mxn"] = 9_000_000
    assert not expediente.validar(e, hoy=HOY).ok
