"""Comparaciones puras (sin base de datos) de un mes importado: con el calendario manual, con la versión
validada anterior y con las horas de Jira. Reglas en docs/attendance-import.md."""
from dataclasses import dataclass
from datetime import date, timedelta

DAY_OFF_KIND = {"holiday": "holiday", "vacation": "vacation", "company_day": "compensation", "strike": "absence"}
DAY_OFF_NAME = {"strike": "Huelga"}   # lo que era ese día, tal como lo escribe el proveedor: queda como nombre del día libre

SAME, IMPORTED_ONLY, MANUAL_ONLY, DIFFERENT = "same", "imported_only", "manual_only", "different"
IMPORTED, MANUAL = "imported", "manual"


@dataclass
class CalendarRow:
    day: date
    imported: str | None      # tipo de día libre según el PDF (kind de days_off) o None si trabajó
    manual: str | None        # tipo de día libre que ya había en el calendario o None
    manual_origin: str | None
    state: str
    default: str              # lado que se aplica si el usuario no elige


def calendar_rows(days: list[tuple[date, str]], days_off: dict[date, tuple[str, str]], provider: str) -> list[CalendarRow]:
    """Una fila por cada día donde el PDF y el calendario dicen algo. days: (día, kind del PDF);
    days_off: día -> (kind, origin) del calendario."""
    rows = []
    for day, kind in days:
        imported = DAY_OFF_KIND.get(kind)
        manual, origin = days_off.get(day, (None, None))
        if imported is None and manual is None:
            continue
        if imported == manual:
            state, default = SAME, IMPORTED  # se vincula con el proveedor
        elif manual is None:
            state, default = IMPORTED_ONLY, IMPORTED
        elif imported is None:
            # Un día que importamos antes y el PDF nuevo ya no trae se quita; uno puesto a mano se respeta.
            state, default = MANUAL_ONLY, IMPORTED if origin == provider else MANUAL
        else:
            state, default = DIFFERENT, IMPORTED
        rows.append(CalendarRow(day, imported, manual, origin, state, default))
    return rows


@dataclass
class CalendarPlan:
    upserts: list[tuple[date, str]]   # (día, kind de days_off) que se guardan con el origen del proveedor
    deletes: list[date]               # días del calendario que se quitan


def plan_calendar(rows: list[CalendarRow], choices: dict[date, str]) -> CalendarPlan:
    plan = CalendarPlan([], [])
    for row in rows:
        if choices.get(row.day, row.default) != IMPORTED:
            continue
        if row.imported:
            plan.upserts.append((row.day, row.imported))
        else:
            plan.deletes.append(row.day)
    return plan


def day_changes(before: dict[date, tuple], after: dict[date, tuple]) -> list[dict]:
    """Diferencias entre dos versiones de un mes. Cada día: (kind, trabajado, teórico)."""
    out = []
    for day in sorted(before.keys() | after.keys()):
        if before.get(day) != after.get(day):
            old, new = before.get(day), after.get(day)
            out.append({"day": day, "before": old and {"kind": old[0], "worked": old[1], "theoretical": old[2]},
                        "after": new and {"kind": new[0], "worked": new[1], "theoretical": new[2]}})
    return out


def weekly(days: list[tuple[date, int, int, int]]) -> list[dict]:
    """Agrupa por semana (lunes a domingo): (día, trabajado en el PDF, teórico, imputado en Jira)."""
    weeks: dict[date, dict] = {}
    for day, worked, theoretical, jira in days:
        start = day - timedelta(days=day.weekday())
        week = weeks.setdefault(start, {"start": start, "worked": 0, "theoretical": 0, "jira": 0})
        week["worked"] += worked
        week["theoretical"] += theoretical
        week["jira"] += jira
    return [weeks[k] for k in sorted(weeks)]


def missing_months(today: date, loaded: set[str]) -> list[str]:
    """Meses del año en curso, hasta el actual, de los que no hay ningún PDF. Sin PDFs cargados no se avisa."""
    if not loaded:
        return []
    months = [f"{today.year}-{m:02d}" for m in range(1, today.month + 1)]
    return [m for m in months if m not in loaded]
