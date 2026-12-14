"""Motor de cálculo. Funciones puras, sin base de datos ni red. Todo en minutos."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass(frozen=True)
class Calendar:
    week_template: tuple[int, int, int, int, int]  # lunes..viernes
    special: tuple[tuple[date, date, int], ...] = ()
    days_off: dict[date, float] = field(default_factory=dict)

    def capacity(self, day: date) -> float:
        if day.weekday() > 4:
            return 0.0
        minutes = self.week_template[day.weekday()]
        for start, end, per_day in self.special:
            if start <= day <= end:
                minutes = per_day
                break
        return minutes * (1.0 - min(1.0, self.days_off.get(day, 0.0)))

    def capacity_between(self, start: date, end: date) -> float:
        return sum(self.capacity(d) for d in days(start, end))


@dataclass(frozen=True)
class PhaseSpan:
    start: date
    end: date | None
    percent: float


@dataclass
class ProjectData:
    id: int
    phases: list[PhaseSpan]
    logged: dict[date, float]  # minutos por día

    @property
    def start(self) -> date | None:
        return min((p.start for p in self.phases), default=None)

    @property
    def end(self) -> date | None:
        """None si el proyecto no tiene fases o alguna está abierta."""
        if not self.phases or any(p.end is None for p in self.phases):
            return None
        return max(p.end for p in self.phases)

    def percent_on(self, day: date) -> float:
        return sum(p.percent for p in self.phases if p.start <= day and (p.end is None or day <= p.end))


def days(start: date, end: date) -> Iterable[date]:
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def target(project: ProjectData, cal: Calendar, start: date, end: date) -> float:
    return sum(cal.capacity(d) * project.percent_on(d) / 100 for d in days(start, end))


def logged(project: ProjectData, start: date, end: date) -> float:
    return sum(m for d, m in project.logged.items() if start <= d <= end)


def debt_before(project: ProjectData, cal: Calendar, day: date) -> float:
    """Minutos que faltan (positivo) o sobran (negativo) desde el inicio hasta el día anterior a `day`.

    Cada día usa el porcentaje vigente en ese momento, así que bajar la asignación no reescribe el pasado.
    """
    if project.start is None or project.start >= day:
        return 0.0
    last = day - timedelta(days=1)
    return target(project, cal, project.start, last) - logged(project, project.start, last)


def status_for(logged_min: float, target_full: float, target_elapsed: float, under_pct: float) -> str:
    """over (rojo), ok (verde), under (aviso: muy por debajo) o none (sin asignación ni horas)."""
    if target_full <= 0 and logged_min <= 0:
        return "none"
    if logged_min > target_full + 1:
        return "over"
    if target_elapsed > 0 and logged_min < target_elapsed * (1 - under_pct / 100):
        return "under"
    return "ok"


def _fit(wanted: list[float], low: list[float], high: list[float], budget: float) -> list[float]:
    """Reparte `budget` respetando límites, restando a todos el mismo desplazamiento."""
    budget = min(max(budget, sum(low)), sum(high))
    if not wanted:
        return []
    lo = min(w - h for w, h in zip(wanted, high))
    hi = max(w - floor for w, floor in zip(wanted, low))
    for _ in range(100):
        mid = (lo + hi) / 2
        total = sum(min(h, max(floor, w - mid)) for w, floor, h in zip(wanted, low, high))
        if total > budget:
            lo = mid
        else:
            hi = mid
    return [min(h, max(floor, w - hi)) for w, floor, h in zip(wanted, low, high)]


@dataclass
class Recommendation:
    project_id: int
    base: float          # lo que toca por asignación esta semana
    recommended: float   # base corregida para compensar
    debt: float          # desfase acumulado antes de la semana
    weeks_left: float | None
    needed_per_week: float | None  # corrección semanal para llegar igualado al final
    residual_at_end: float | None  # desfase que quedaría aun corrigiendo al máximo
    outlook: str  # balanced | this_week | before_end | unrecoverable | open


def recommend_week(
    projects: list[ProjectData],
    cal: Calendar,
    week_start: date,
    max_shift_pct: float,
    max_extra: float,
    tolerance: float = 30.0,
    debt_until: date | None = None,
) -> list[Recommendation]:
    """Recomendación semanal.

    Parte de la asignación de la semana y mueve horas entre proyectos para reducir el desfase.
    `max_shift_pct` limita cuánto puede subir o bajar un proyecto (como % de las horas asignadas
    de la semana). El total no supera las horas asignadas salvo que `max_extra` lo permita.
    """
    week_end = week_start + timedelta(days=6)
    bases = [target(p, cal, week_start, week_end) for p in projects]
    # En semanas futuras el desfase se corta en `debt_until`: lo aún no vivido no cuenta como pendiente.
    debts = [debt_before(p, cal, min(week_start, debt_until or week_start)) for p in projects]
    assigned = sum(bases)
    shift = assigned * max_shift_pct / 100

    low = [max(0.0, b - shift) if b > 0 else 0.0 for b in bases]
    high = [b + shift if b > 0 else 0.0 for b in bases]
    wanted = [b + d for b, d in zip(bases, debts)]
    # Lo que cada proyecto "pediría" dentro de sus límites. Si en conjunto es menos que lo asignado
    # (se va por delante), se recomienda menos; si es más, no se pasa de lo asignado + extra permitido.
    desired = sum(min(h, max(lo, w)) for w, lo, h in zip(wanted, low, high))
    result = _fit(wanted, low, high, min(assigned + max_extra, desired))
    full_week = sum(cal.week_template)
    out: list[Recommendation] = []
    for p, base, rec, debt in zip(projects, bases, result, debts):
        weeks_left = needed = residual = None
        if p.end is not None and full_week:
            weeks_left = cal.capacity_between(week_start, p.end) / full_week if p.end >= week_start else 0.0
        if weeks_left:
            needed = debt / max(weeks_left, 1.0)
            reachable = shift * max(weeks_left, 1.0)
            residual = max(0.0, abs(debt) - reachable) * (1 if debt > 0 else -1)
        if abs(debt) <= tolerance:
            outlook = "balanced"
        elif base > 0 and abs((rec - base) - debt) <= tolerance:
            outlook = "this_week"
        elif p.end is None:
            outlook = "open"
        elif weeks_left and abs(residual) <= tolerance:
            outlook = "before_end"
        else:
            outlook = "unrecoverable"
            if not weeks_left:
                residual = debt
        out.append(Recommendation(p.id, base, rec, debt, weeks_left, needed, residual, outlook))
    return out


def today_plan(
    recommendations: list[Recommendation], projects: list[ProjectData], cal: Calendar, today: date
) -> dict[int, float]:
    """Reparte lo que queda de la semana entre los días laborables restantes y devuelve la parte de hoy."""
    week_start = monday_of(today)
    remaining_capacity = cal.capacity_between(today, week_start + timedelta(days=6))
    today_capacity = cal.capacity(today)
    by_id = {p.id: p for p in projects}
    pending = {
        r.project_id: max(0.0, r.recommended - logged(by_id[r.project_id], week_start, today - timedelta(days=1)))
        for r in recommendations
    }
    if remaining_capacity <= 0 or today_capacity <= 0:
        return {pid: 0.0 for pid in pending}
    # Si lo pendiente no cabe en lo que queda de semana, se escala para no pedir más que la jornada.
    scale = min(1.0, remaining_capacity / sum(pending.values())) if sum(pending.values()) else 1.0
    return {pid: value * scale * today_capacity / remaining_capacity for pid, value in pending.items()}
