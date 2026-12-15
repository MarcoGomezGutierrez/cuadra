"""Cálculo puro del teletrabajo (sin base de datos). Reglas en docs/attendance-import.md.

El objetivo es un porcentaje de las horas trabajadas en una ventana móvil alrededor de hoy (mitad antes, mitad
después). Horas de la ventana = trabajadas hasta ayer + tiempo teórico de los días laborables que quedan.
"""
from dataclasses import dataclass
from datetime import date, timedelta

from app.services.engine import Calendar

DEFAULT_PERCENT = 30.0
DEFAULT_WINDOW_MONTHS = 3
DAYS_PER_MONTH = 30.4375


@dataclass(frozen=True)
class Phase:
    start: date
    end: date | None
    percent: float
    window_months: int


@dataclass(frozen=True)
class Thresholds:
    amber_margin: float = 5
    low_target_above: float = 50
    low_gap: float = 15


@dataclass(frozen=True)
class WorkedDay:
    day: date
    worked: int
    telework: int
    possible: int


def active_phase(phases: list[Phase], day: date) -> Phase:
    for phase in phases:
        if phase.start <= day and (phase.end is None or day <= phase.end):
            return phase
    return Phase(date.min, None, DEFAULT_PERCENT, DEFAULT_WINDOW_MONTHS)


def window(today: date, months: int) -> tuple[date, date]:
    half = timedelta(days=round(months * DAYS_PER_MONTH / 2))
    return today - half, today + half


def status(percent: float, target: float, th: Thresholds) -> tuple[str, bool]:
    """(ok | warn | over, muy por debajo). «Muy por debajo» solo avisa con objetivos altos."""
    state = "ok" if percent <= target else "warn" if percent <= target + th.amber_margin else "over"
    low = target > th.low_target_above and percent < target - th.low_gap
    return state, low


def allowed(days: list[WorkedDay], phases: list[Phase]) -> float:
    """Minutos de teletrabajo que permiten esos días: cada uno contra la fase que estaba vigente ese día."""
    return sum(active_phase(phases, d.day).percent / 100 * d.worked for d in days)


def weighted_target(days: list[WorkedDay], phases: list[Phase], fallback: float) -> float:
    """Objetivo medio de unos días (porcentaje), ponderado por lo trabajado en cada fase."""
    worked = sum(d.worked for d in days)
    return round(100 * allowed(days, phases) / worked, 1) if worked else fallback


def segments(days: list[WorkedDay], phases: list[Phase]) -> list[dict]:
    """Los tramos consecutivos del rango que cubre una misma fase, en orden cronológico: su objetivo, lo trabajado, el
    límite que permite y lo usado. Los días que ninguna fase cubre salen como tramo «por defecto»."""
    runs: list[tuple[Phase, list[WorkedDay]]] = []
    for d in sorted((d for d in days if d.worked), key=lambda d: d.day):
        phase = active_phase(phases, d.day)
        if runs and runs[-1][0] == phase:
            runs[-1][1].append(d)
        else:
            runs.append((phase, [d]))
    return [{"percent": phase.percent, "start": rows[0].day, "end": rows[-1].day, "default": phase not in phases,
             "worked": sum(d.worked for d in rows), "limit": round(phase.percent / 100 * sum(d.worked for d in rows)),
             "used": sum(d.telework + d.possible for d in rows)} for phase, rows in runs]


def evaluate(today: date, phase: Phase, days: list[WorkedDay], cal: Calendar, th: Thresholds,
             phases: list[Phase] | None = None) -> dict:
    """phases: todas las fases, para que los días ya trabajados cuenten contra la fase de su momento (si se omite,
    todo cuenta contra phase). Lo que queda de ventana usa siempre la fase de hoy."""
    start, end = window(today, phase.window_months)
    past = [d for d in days if start <= d.day < today]
    elapsed_target = weighted_target(past, phases, phase.percent) if phases is not None else phase.percent
    past_limit = allowed(past, phases) if phases is not None else phase.percent / 100 * sum(d.worked for d in past)
    worked = sum(d.worked for d in past)
    confirmed = sum(d.telework for d in past)
    possible = sum(d.possible for d in past)
    remaining = int(cal.capacity_between(today, end))
    total = worked + remaining
    limit = past_limit + phase.percent / 100 * remaining
    used = confirmed + possible  # el posible teletrabajo cuenta como teletrabajo (criterio conservador)
    left = limit - used
    pct_confirmed = 100 * confirmed / worked if worked else 0.0
    pct_used = 100 * used / worked if worked else 0.0
    state, low = status(pct_used, elapsed_target, th)
    today_minutes = int(cal.capacity(today))
    share = min(1.0, max(0.0, left / remaining)) if remaining else 0.0
    telework_today = round(today_minutes * share)
    return {
        "window_start": start, "window_end": end, "target": phase.percent, "target_elapsed": elapsed_target,
        "segments": segments(past, phases) if phases is not None else [], "window_months": phase.window_months,
        "worked": worked, "telework": confirmed, "possible_telework": possible, "remaining": remaining, "total": total,
        "limit": round(limit), "used": used, "left": round(left),
        "percent_confirmed": round(pct_confirmed, 1), "percent_used": round(pct_used, 1),
        "status": state, "far_below": low, "exceeded": left < 0,
        "today": {"minutes": today_minutes, "telework": telework_today, "onsite": today_minutes - telework_today,
                  "margin": bool(today_minutes) and left >= remaining > 0},
    }


def granularity(start: date, end: date) -> str:
    """Cómo agrupar un rango para analizarlo: por día, por semana o por mes."""
    span = (end - start).days + 1
    return "day" if span <= 35 else "week" if span <= 190 else "month"


def bucket_start(day: date, unit: str) -> date:
    return day if unit == "day" else day - timedelta(days=day.weekday()) if unit == "week" else day.replace(day=1)


def next_bucket(start: date, unit: str) -> date:
    if unit == "month":
        return date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    return start + timedelta(days=1 if unit == "day" else 7)


def totals(days: list[WorkedDay], phases: list[Phase], fallback: float) -> dict:
    worked = sum(d.worked for d in days)
    telework = sum(d.telework for d in days)
    possible = sum(d.possible for d in days)
    used = telework + possible  # el posible teletrabajo cuenta como teletrabajo, como en el resto de la página
    return {
        "worked": worked, "telework": telework, "possible_telework": possible, "onsite": max(0, worked - used),
        "percent_confirmed": round(100 * telework / worked, 1) if worked else 0.0,
        "percent_used": round(100 * used / worked, 1) if worked else 0.0,
        "days": sum(1 for d in days if d.worked), "telework_days": sum(1 for d in days if d.telework + d.possible),
        "target": weighted_target(days, phases, fallback),
    }


def summarize(start: date, end: date, days: list[WorkedDay], phases: list[Phase], th: Thresholds) -> dict:
    """Teletrabajo de un rango cualquiera, total y por tramos (día, semana o mes). El objetivo es el de las fases que
    cubren esos días, ponderado por lo trabajado en cada una; sin trabajo, el de la fase del último día del tramo."""
    inside = [d for d in days if start <= d.day <= end]
    unit = granularity(start, end)
    buckets, cursor = [], bucket_start(start, unit)
    while cursor <= end:
        following = next_bucket(cursor, unit)
        low, high = max(cursor, start), min(following - timedelta(days=1), end)
        buckets.append({"start": low, "end": high, **totals([d for d in inside if low <= d.day <= high], phases, active_phase(phases, high).percent)})
        cursor = following
    whole = totals(inside, phases, active_phase(phases, end).percent)
    state, far_below = status(whole["percent_used"], whole["target"], th)
    parts = segments(inside, phases)
    return {"start": start, "end": end, "unit": unit, "status": state, "far_below": far_below, **whole,
            "segments": parts, "varies": len({p["percent"] for p in parts}) > 1, "buckets": buckets}


def months_between(start: date, end: date) -> list[str]:
    out, day = [], date(start.year, start.month, 1)
    while day <= end:
        out.append(f"{day.year}-{day.month:02d}")
        day = date(day.year + (day.month == 12), day.month % 12 + 1, 1)
    return out
