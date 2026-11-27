import pytest

from pyme_agentica import datos, expediente, pipeline, recordatorios


def test_dependencias_y_siguientes(tmp_path):
    e = pipeline.Estado(tmp_path / "estado.json")
    listos = {p.id for p in e.siguientes()}
    assert {"prerrequisitos", "busqueda-marca", "dominios"} <= listos
    assert "constitucion" not in listos
    with pytest.raises(ValueError):
        e.actualizar("constitucion", "hecho")
    for pid in ("prerrequisitos", "busqueda-marca", "denominacion"):
        e.actualizar(pid, "hecho", folio="F-1")
    e.guardar()
    e2 = pipeline.Estado(tmp_path / "estado.json")
    assert "constitucion" in {p.id for p in e2.siguientes()}
    assert e2.data["pasos"]["denominacion"]["folio"] == "F-1"


def test_todo_paso_tiene_playbook():
    for p in pipeline.definicion():
        assert datos.ruta("playbooks", f"{p.id}.md").exists(), p.id


def test_ics():
    exp = expediente.cargar(datos.ruta("ejemplos", "expediente.ejemplo.json"))
    ics = recordatorios.a_ics(recordatorios.eventos(exp))
    assert ics.startswith("BEGIN:VCALENDAR") and "Informe anual SAS" in ics
