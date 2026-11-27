"""Calendario de obligaciones recurrentes en formato iCalendar (.ics).

Es la parte del proceso que más se repite año con año y la más fácil de automatizar por completo.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
from uuid import uuid5, NAMESPACE_URL


@dataclass
class Evento:
    titulo: str
    fecha: date
    descripcion: str
    rrule: str | None = None


def eventos(exp: dict[str, Any], desde: date | None = None) -> list[Evento]:
    desde = desde or date.today()
    anio = desde.year + (1 if desde.month > 3 else 0)
    ev = [
        Evento("Informe anual SAS ante la SE", date(anio, 3, 1),
               "Presentar durante marzo el informe de situación financiera en el sistema de la SE (LGSM art. 272).",
               "FREQ=YEARLY"),
        Evento("Declaración anual persona moral", date(anio, 3, 20),
               "Vence el 31 de marzo. Recordatorio con margen.", "FREQ=YEARLY"),
        Evento("Pagos provisionales ISR e IVA", _proximo_dia(desde, 12),
               "Vencen el día 17. Revisa ingresos cobrados del mes anterior.", "FREQ=MONTHLY"),
        Evento("Revisar tope de ingresos SAS", date(desde.year, 12, 1) if desde.month < 12 else date(desde.year + 1, 12, 1),
               "Compara ingresos del año contra el límite SAS vigente; si se rebasa hay que transformar la sociedad.",
               "FREQ=YEARLY"),
    ]
    emp = exp.get("empresa", {})
    if emp.get("regimen_fiscal") == "resico_pm" and emp.get("iva_opcion_7"):
        enero = date(desde.year, 1, 20) if desde <= date(desde.year, 1, 20) else date(desde.year + 1, 1, 20)
        ev.append(Evento("Aviso opción IVA 7% (RESICO)", enero,
                         "Presentar dentro de los 30 días siguientes al primer cobro del año (LIF 2027 art. 25 fr. XVIII).",
                         "FREQ=YEARLY"))
    for a in exp.get("accionistas", []):
        vig = (a.get("efirma") or {}).get("vigente_hasta")
        if vig:
            f = date.fromisoformat(vig) - timedelta(days=45)
            ev.append(Evento(f"Renovar e.firma de {a['nombre']}", max(f, desde),
                             f"La e.firma vence el {vig}. Se renueva en línea con SAT ID o en cita."))
    for d in exp.get("dominios", []):
        ev.append(Evento(f"Revisar renovación de {d['nombre']}", date(desde.year + 1, desde.month, 1),
                         "Confirma la fecha real de vencimiento con tu registrador.", "FREQ=YEARLY"))
    return ev


def _proximo_dia(desde: date, dia: int) -> date:
    f = desde.replace(day=dia)
    if f < desde:
        f = (f.replace(day=1) + timedelta(days=32)).replace(day=dia)
    return f


def a_ics(evs: list[Evento]) -> str:
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")

    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//pyme-agentica-mx//ES", "CALSCALE:GREGORIAN"]
    for e in evs:
        uid = uuid5(NAMESPACE_URL, f"pyme-agentica-mx/{e.titulo}/{e.fecha}")
        lineas += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTART;VALUE=DATE:{e.fecha:%Y%m%d}",
                   f"SUMMARY:{esc(e.titulo)}", f"DESCRIPTION:{esc(e.descripcion)}"]
        if e.rrule:
            lineas.append(f"RRULE:{e.rrule}")
        lineas += ["BEGIN:VALARM", "TRIGGER:-P3D", "ACTION:DISPLAY", f"DESCRIPTION:{esc(e.titulo)}", "END:VALARM", "END:VEVENT"]
    lineas.append("END:VCALENDAR")
    return "\r\n".join(lineas) + "\r\n"
