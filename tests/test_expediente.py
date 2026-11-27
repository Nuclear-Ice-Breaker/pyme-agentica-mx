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


def test_campos_vacios_son_faltantes_no_errores():
    e = copy.deepcopy(EJ)
    a = e["accionistas"][0]
    a["curp"] = ""
    a["rfc"] = ""
    del a["correo"]
    r = expediente.validar(e, hoy=HOY)
    assert r.ok, [h.mensaje for h in r.errores]
    campos = {h.campo for h in r.faltantes}
    assert {"accionistas/0/curp", "accionistas/0/rfc", "accionistas/0/correo"} <= campos
    # las reglas de negocio se siguen evaluando: también pide domicilio fiscal
    assert "empresa/domicilio_fiscal" in campos


def test_formato_incorrecto_sigue_siendo_error():
    e = copy.deepcopy(EJ)
    e["accionistas"][0]["curp"] = "NO-ES-CURP"
    assert not expediente.validar(e, hoy=HOY).ok
