"""Importador del PDF «Resumen de tiempo trabajado» de Sesame, en español.

Se lee el texto del PDF y se interpreta con expresiones regulares. No se guarda ni el nombre ni el DNI:
solo se comprueba que el documento es de este proveedor.
Si el documento parece de Sesame pero algo no encaja (una línea de día que no se entiende, o los totales no
suman), se avisa de que el formato ha cambiado en vez de guardar datos dudosos.
"""
import re
from datetime import date, datetime, time
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app.exceptions import AppError
from app.integrations.attendance.base import ParsedDay, ParsedMonth, ParsedSegment
from app.utils.i18n import tr

# Topes para que un PDF corrupto o malicioso no sature la memoria: pypdf ya limita cada flujo descomprimido; esto limita el conjunto.
MAX_PDF_PAGES = 40
MAX_PDF_TEXT_CHARS = 2_000_000

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
MODES = {"biométrico": "onsite", "biometrico": "onsite", "web": "web"}
RANGE_KINDS = {"festivo": "holiday", "vacaciones": "vacation", "sin tiempo teórico": "none",
               "compensación de jornada": "company_day"}
WEEKDAY = r"(?:Lunes|Martes|Miércoles|Jueves|Viernes|Sábado|Domingo)"
SHORT = r"(?:Lun|Mar|Mié|Jue|Vie|Sáb|Dom)"
DURATION = r"[+-]?\d+:\d{2}h"
BREAK = r"(?:—|\d+:\d{2}h|\d+ min)"   # el descanso del día: vacío, o el tiempo de las pausas en horas o en minutos

TITLE = re.compile(r"^Resumen de tiempo trabajado$")
PERIOD = re.compile(r"^Del (\d{1,2}) de (\w+)(?: de (\d{4}))? al (\d{1,2}) de (\w+)(?: de (\d{4}))?$")
ACCUMULATED = re.compile(rf"^({DURATION})\s*Del año, desde el (\d{{2}})/(\d{{2}})(?:/(\d{{4}}))?")
YEAR_IN_TITLE = re.compile(r"\b(20\d{2})\b")
GENERATED = re.compile(r"^Generado automáticamente el (\d{2})/(\d{2})/(\d{4}) a las (\d{2}):(\d{2})")
DAY_ROW = re.compile(
    rf"^{WEEKDAY} (\d{{2}})/(\d{{2}})(?:/(\d{{4}}))? (\d{{2}}:\d{{2}}|—) / (\d{{2}}:\d{{2}}|—) {BREAK} "
    rf"({DURATION}) ({DURATION}) ({DURATION})(?: (.+))?$")
SEGMENT_ROW = re.compile(
    rf"^Trabajo - (.+?) (\d{{2}}:\d{{2}}) / (\d{{2}}:\d{{2}}|—) {BREAK} ({DURATION}) (.+)$")
RANGE_START = re.compile(rf"^{SHORT} (\d{{2}})(?: – {SHORT} (\d{{2}}))?\s*$", re.IGNORECASE)
RANGE_KIND = re.compile(r"^(.+?)(?: · (\d+) días?)? —(?: —){4}$")
# Fichajes que no son trabajo: pausas («Descanso - Comida (no remunerado) 14:02 / 14:30 27 min — Web»). No cuentan como horas.
REST_ROW = re.compile(rf"^Descanso - (.+?) \d{{2}}:\d{{2}} / (?:\d{{2}}:\d{{2}}|—) (?:{DURATION}|\d+ min) (?:—|{DURATION}) (.+)$")
# Un día sin fichajes cuyo tipo va en la línea siguiente («Huelga (no remunerado) (08:45) — — 00:00h — 00:00h»).
DAY_ONLY = re.compile(rf"^{WEEKDAY} (\d{{2}})/(\d{{2}})(?:/(\d{{4}}))?$")
STRIKE_ROW = re.compile(rf"^Huelga \(no remunerado\) \(\d{{2}}:\d{{2}}\) —(?: —)* {DURATION} — {DURATION}$")
STARTS_LIKE_DAY = re.compile(rf"^(?:{WEEKDAY}|{SHORT}) \d{{2}}")


def changed(detail: str) -> AppError:
    return AppError(422, tr(
        f"El PDF parece de Sesame pero su formato ha cambiado ({detail}). La aplicación necesita una corrección: "
        "abre una incidencia en GitHub para avisar del fallo.",
        f"The PDF looks like Sesame's but its layout has changed ({detail}). The app needs a fix: "
        "please open a GitHub issue to report the bug."))


def invalid() -> AppError:
    return AppError(422, tr("Este PDF no es un PDF válido de Sesame.", "This is not a valid Sesame PDF."))


def minutes(text: str) -> int:
    sign = -1 if text.startswith("-") else 1
    hours, mins = text.lstrip("+-").rstrip("h").split(":")
    return sign * (int(hours) * 60 + int(mins))


def clock(text: str) -> time | None:
    return None if text == "—" else time(int(text[:2]), int(text[3:5]))


def mode_of(text: str | None) -> str | None:
    return None if text is None else MODES.get(text.strip().lower(), "other")


def extract_text(data: bytes) -> tuple[str, str]:
    """Texto del PDF y el título de sus propiedades (puede venir vacío)."""
    try:
        reader = PdfReader(BytesIO(data))
        if len(reader.pages) > MAX_PDF_PAGES:
            raise invalid()
        texts, size = [], 0
        for page in reader.pages:  # se corta en cuanto el texto acumulado pasa el tope, sin extraer el resto
            texts.append(page.extract_text() or "")
            size += len(texts[-1])
            if size > MAX_PDF_TEXT_CHARS:
                raise invalid()
        return "\n".join(texts), str((reader.metadata.title if reader.metadata else "") or "")
    except (PyPdfError, ValueError, KeyError, OSError):
        raise invalid() from None
    except MemoryError:  # un PDF que pide más memoria de la que hay se rechaza en vez de tumbar la aplicación
        raise AppError(422, tr("Este PDF necesita demasiada memoria para leerse.", "This PDF needs too much memory to be read.")) from None


def find_year(lines: list[str], title: str, hint: int | None) -> int:
    """El año del mes: el del periodo, el de las fechas del documento, el del título del PDF o el que da el usuario."""
    for pattern, group in ((PERIOD, 3), (PERIOD, 6), (DAY_ROW, 3), (ACCUMULATED, 4)):  # el año del saldo acumulado es el último recurso: puede ser de un año anterior
        for line in lines:
            if (m := pattern.match(line)) and m.group(group):
                return int(m.group(group))
    if (m := YEAR_IN_TITLE.search(title)):
        return int(m.group(1))
    if hint:
        return hint
    raise AppError(422, tr("No se encuentra el año en el PDF: indica de qué año es.", "The year is not in the PDF: say which year it is."),
                   code="year_required")


def make_date(year: int, month: int, day: int) -> date:
    try:
        return date(year, month, day)
    except ValueError:
        raise changed(f"{day:02d}/{month:02d}/{year}") from None


def month_number(name: str) -> int:
    if name.lower() not in MONTHS:
        raise invalid()
    return MONTHS[name.lower()]


def read_header(lines: list[str], year: int) -> dict:
    period = next((m for line in lines if (m := PERIOD.match(line))), None)
    if not any(TITLE.match(line) for line in lines) or not period:
        raise invalid()
    d1, m1, y1, d2, m2, y2 = period.groups()
    start = make_date(int(y1 or year), month_number(m1), int(d1))
    end = make_date(int(y2 or year), month_number(m2), int(d2))
    if (start.year, start.month) != (end.year, end.month):
        raise AppError(422, tr("El periodo del PDF abarca más de un mes: descarga la vista mensual.",
                               "The PDF period spans more than one month: download the monthly view."))
    values = {}
    for label, key in (("Tiempo teórico", "theoretical"), ("Tiempo trabajado", "worked"), ("Saldo del periodo", "balance")):
        index = lines.index(label) if label in lines else -1
        if index < 0 or index + 1 >= len(lines) or not re.fullmatch(DURATION, lines[index + 1]):
            raise changed(label)
        values[key] = minutes(lines[index + 1])
    accumulated = next((m for line in lines if (m := ACCUMULATED.match(line))), None)
    if not accumulated:
        raise changed("Saldo acumulado")
    generated = next((m for line in lines if (m := GENERATED.match(line))), None)
    return {
        "start": start, "end": end, **values,
        "accumulated": minutes(accumulated.group(1)),
        "since": make_date(int(accumulated.group(4) or year), int(accumulated.group(3)), int(accumulated.group(2))),
        "generated": datetime(int(generated.group(3)), int(generated.group(2)), int(generated.group(1)),
                              int(generated.group(4)), int(generated.group(5))) if generated else None,
    }


def read_days(lines: list[str], start: date) -> list[ParsedDay]:
    days: list[ParsedDay] = []
    pending: list[date] | None = None  # días de un rango a la espera de su línea «Festivo · 2 días»
    lone: date | None = None  # día sin fichajes a la espera de su línea «Huelga (no remunerado)»
    for line in lines:
        if lone is not None:
            if not STRIKE_ROW.match(line):
                raise changed(f"«{line[:40]}»")
            days.append(ParsedDay(day=lone, kind="strike"))  # Sesame ya no cuenta su tiempo teórico ni lo trabajado
            lone = None
        elif pending is not None:
            kind_match = RANGE_KIND.match(line)
            if not kind_match:
                raise changed(f"«{line[:40]}»")
            name = kind_match.group(1).strip().lower()
            if name not in RANGE_KINDS:
                raise changed(tr(f"tipo de día desconocido «{kind_match.group(1).strip()}»",
                                 f"unknown day type «{kind_match.group(1).strip()}»"))
            if RANGE_KINDS[name] != "none":
                days += [ParsedDay(day=d, kind=RANGE_KINDS[name]) for d in pending]
            pending = None
        elif (row := DAY_ROW.match(line)):
            day, month, year, enter, leave, worked, theoretical, _balance, mode = row.groups()
            parsed = ParsedDay(day=make_date(int(year or start.year), int(month), int(day)), kind="none", worked=minutes(worked),
                               theoretical=minutes(theoretical), first_in=clock(enter), last_out=clock(leave),
                               mode=mode_of(mode), open=leave == "—")
            days.append(parsed)
        elif REST_ROW.match(line):
            if not days:
                raise changed(f"«{line[:40]}»")
        elif (seg := SEGMENT_ROW.match(line)):
            if not days:
                raise changed(f"«{line[:40]}»")
            label, enter, leave, spent, mode = seg.groups()
            days[-1].segments.append(ParsedSegment(label.strip(), clock(enter), clock(leave), minutes(spent), mode_of(mode) or "other"))
        elif (rng := RANGE_START.match(line)):
            first = int(rng.group(1))
            last = int(rng.group(2) or rng.group(1))
            try:
                pending = [date(start.year, start.month, n) for n in range(first, last + 1)]
            except ValueError:
                raise changed(f"«{line[:40]}»") from None
        elif (only := DAY_ONLY.match(line)):
            lone = make_date(int(only.group(3) or start.year), int(only.group(2)), int(only.group(1)))
        elif STARTS_LIKE_DAY.match(line):
            raise changed(f"«{line[:40]}»")  # parece una fila de día pero no se entiende
    if lone is not None:
        raise changed(tr("un día sin su tipo", "a day without its type"))
    if pending is not None:  # el documento acaba antes de la línea que dice qué tipo de días son
        raise changed(tr("un rango de días sin su tipo", "a range of days without its type"))
    return days


def check_totals(header: dict, days: list[ParsedDay]) -> None:
    # Cada fila va redondeada al minuto y el total suma segundos: como mucho 1 minuto de diferencia por día.
    if abs(sum(d.worked for d in days) - header["worked"]) > sum(1 for d in days if d.worked):
        raise changed(tr("las horas trabajadas no suman el total", "worked hours do not add up to the total"))
    if sum(d.theoretical for d in days) != header["theoretical"]:
        raise changed(tr("las horas teóricas no suman el total", "theoretical hours do not add up to the total"))
    if any(not header["start"] <= d.day <= header["end"] for d in days):
        raise changed(tr("hay días fuera del periodo", "there are days outside the period"))


class SesamePdf:
    provider = "sesame"
    name = "Sesame"

    def detect(self, data: bytes) -> bool:
        try:
            lines = [line.strip() for line in extract_text(data)[0].splitlines()]
            return any(TITLE.match(line) for line in lines) and any(PERIOD.match(line) for line in lines)
        except AppError:
            return False

    def parse(self, data: bytes, year: int | None = None) -> ParsedMonth:
        text, title = extract_text(data)
        return self.parse_text(text, year, title)

    def parse_text(self, text: str, year: int | None = None, title: str = "") -> ParsedMonth:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not any(TITLE.match(line) for line in lines) or not any(PERIOD.match(line) for line in lines):
            raise invalid()
        header = read_header(lines, find_year(lines, title, year))
        body = lines[next((i for i, line in enumerate(lines) if line.startswith("Fechas Entrada/Salida")), len(lines)):]
        body = [line for line in body if not line.startswith(("Fechas Entrada/Salida", "SEMANA ·", "Página "))]
        end = next((i for i, line in enumerate(body) if line.startswith("TOTAL DEL PERIODO")), None)
        if end is None:
            raise changed("TOTAL DEL PERIODO")
        days = sorted(read_days(body[:end], header["start"]), key=lambda d: d.day)
        check_totals(header, days)
        start = header["start"]
        return ParsedMonth(self.provider, f"{start.year}-{start.month:02d}", start, header["end"], header["generated"],
                           header["theoretical"], header["worked"], header["balance"], header["accumulated"],
                           header["since"], days)
