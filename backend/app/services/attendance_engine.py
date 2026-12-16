"""Cálculo puro de fichajes (sin base de datos): clasifica un tramo como teletrabajo o presencial.

Reglas (docs/attendance-import.md):
1. El tipo de fichaje de la empresa decide: teletrabajo, o presencial. Solo se mira ese texto, entero y como
   palabras completas, sin tildes ni mayúsculas; nunca la línea entera ni la columna del modo.
2. Sin tipo de fichaje, el modo manda: presencial es presencial.
3. Modo web sin tipo de fichaje: posible teletrabajo, que se cuenta como teletrabajo salvo que el usuario lo edite.
4. Un tipo que no está en el diccionario queda sin clasificar hasta que el usuario lo clasifique.
"""
import re
import unicodedata
from dataclasses import dataclass

from app.integrations.attendance import ParsedDay

TELEWORK_LABELS = ("teletrabajo", "telework", "teleworking", "remote", "remoto", "remota", "trabajo remoto", "home office",
                   "trabajo en casa")
ONSITE_LABELS = ("normal", "presencial", "oficina", "onsite", "on site", "office")


@dataclass
class DayMinutes:
    telework: int = 0
    onsite: int = 0
    possible_telework: int = 0


def normalise(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " " + " ".join(re.findall(r"[a-z0-9]+", plain.lower())) + " "


def contains_phrase(label: str, phrases: tuple[str, ...]) -> bool:
    text = normalise(label)
    return any(normalise(p) in text for p in phrases)


def label_key(label: str) -> str:
    return normalise(label).strip()


def classify_segment(label: str, mode: str | None, known: dict[str, str] | None = None) -> str:
    """telework | onsite | unknown. known: tipos que el usuario ya clasificó (clave: label_key); mandan sobre el diccionario."""
    if label.strip():
        if known and label_key(label) in known:
            return known[label_key(label)]
        if contains_phrase(label, TELEWORK_LABELS):
            return "telework"  # si el tipo dijera ambas cosas, gana teletrabajo (criterio conservador)
        if contains_phrase(label, ONSITE_LABELS):
            return "onsite"
        return "unknown"
    return "onsite" if mode == "onsite" else "unknown"


def minutes_from_parts(parts: list[tuple[str, str | None, int, str]]) -> DayMinutes:
    """parts: (tipo, modo, minutos, clasificación) de cada tramo."""
    out = DayMinutes()
    for label, mode, minutes, cls in parts:
        if cls == "telework":
            out.telework += minutes
        elif cls == "onsite":
            out.onsite += minutes
        elif not label.strip() and mode == "web":
            out.possible_telework += minutes
    return out


def day_minutes(day: ParsedDay, classes: list[str]) -> DayMinutes:
    """Minutos de teletrabajo, presencial y posible teletrabajo de un día.

    Un día sin tramos cuenta como uno solo con el modo del día. Los tramos suman lo que dicen ellos: el total
    del día puede diferir en un minuto por el redondeo del proveedor.
    """
    if day.segments:
        parts = [(s.label, s.mode, s.minutes, c) for s, c in zip(day.segments, classes, strict=True)]
    else:
        parts = [("", day.mode, day.worked, classify_segment("", day.mode))]
    return minutes_from_parts(parts)
