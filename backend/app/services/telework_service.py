"""Teletrabajo: fases de objetivo, estado de la ventana móvil y recomendación de hoy."""
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.exceptions import AppError
from app.models import AttendanceDay, TeleworkPhase
from app.repository import (
    attendance_repository,
    setting_repository,
    telework_repository,
)
from app.schemas.telework import PhaseIn, ThresholdsIn
from app.services import planning_service, telework_engine
from app.services.telework_engine import Phase, Thresholds, WorkedDay
from app.utils import dates
from app.utils.i18n import tr


def phase_dict(p: TeleworkPhase) -> dict:
    return {"id": p.id, "start_date": p.start_date, "end_date": p.end_date, "percent": p.percent, "window_months": p.window_months}


def worked_days(stored: list[AttendanceDay]) -> list[WorkedDay]:
    """Días con trabajo real. Se trabaja con los minutos clasificados (presencial + teletrabajo + posible): el total del PDF
    puede diferir en algún minuto por redondeo y un día entero en casa no debe salir por debajo del 100 %."""
    return [WorkedDay(d.day, 0 if d.kind != "none" or d.open else d.onsite_minutes + d.telework_minutes + d.possible_telework_minutes,
                      d.telework_minutes, d.possible_telework_minutes) for d in stored]


def state(db: Session) -> dict:
    today = dates.today()
    rows = telework_repository.list_phases(db)
    thresholds = setting_repository.read(db, "telework")
    phases = [Phase(p.start_date, p.end_date, p.percent, p.window_months) for p in rows]
    phase = telework_engine.active_phase(phases, today)
    start, _ = telework_engine.window(today, phase.window_months)
    stored = attendance_repository.validated_days_between(db, start, today - timedelta(days=1))
    days = worked_days(stored)
    loaded = attendance_repository.validated_month_keys(db)
    missing = [m for m in telework_engine.months_between(start, today - timedelta(days=1)) if m not in loaded] if loaded else []
    return {
        "available": bool(days), "pending_days": sum(1 for d in stored if d.possible_telework_minutes and d.kind == "none"), "default_phase": not rows, "phases": [phase_dict(p) for p in rows], "thresholds": thresholds,
        "missing_months": missing,
        **telework_engine.evaluate(today, phase, days, planning_service.calendar(db), Thresholds(**thresholds), phases),
    }


MAX_RANGE_DAYS = 1100


def range_summary(db: Session, start: date, end: date) -> dict:
    """Análisis del teletrabajo de un rango (semana, mes, trimestre o fechas libres) con los meses validados."""
    if end < start:
        raise AppError(422, tr("El fin no puede ser anterior al inicio", "The end cannot be before the start"))
    if (end - start).days >= MAX_RANGE_DAYS:
        raise AppError(422, tr("El rango es demasiado largo (máximo unos tres años)", "The range is too long (about three years at most)"))
    rows = telework_repository.list_phases(db)
    phases = [Phase(p.start_date, p.end_date, p.percent, p.window_months) for p in rows]
    stored = attendance_repository.validated_days_between(db, start, end)
    days = worked_days(stored)
    loaded = attendance_repository.validated_month_keys(db)
    last = min(end, dates.today() - timedelta(days=1))
    missing = [m for m in telework_engine.months_between(start, last) if m not in loaded] if loaded and last >= start else []
    return {
        "available": bool(days), "missing_months": missing,
        "pending_days": sum(1 for d in stored if d.possible_telework_minutes and d.kind == "none"),
        **telework_engine.summarize(start, end, days, phases, Thresholds(**setting_repository.read(db, "telework"))),
    }


def _ensure_no_overlap(rows: list[TeleworkPhase], body: PhaseIn, closing: list[TeleworkPhase], ignore: int | None = None) -> None:
    """Una fase no puede solaparse con otra. Las de closing terminan el día anterior al inicio de la nueva."""
    for p in rows:
        if p.id == ignore:
            continue
        end = body.start_date - timedelta(days=1) if p in closing else p.end_date
        if p.start_date == body.start_date or (p.start_date <= (body.end_date or date.max) and body.start_date <= (end or date.max)):
            raise AppError(409, tr("Se solapa con otra fase de teletrabajo", "It overlaps with another telework phase"))


def add_phase(db: Session, body: PhaseIn) -> dict:
    rows = telework_repository.list_phases(db)
    closing = [p for p in rows if p.end_date is None and p.start_date < body.start_date]
    if closing and body.end_date:  # cerrar la abierta dejaría sin fase todo lo que viene después de la nueva
        raise AppError(409, tr(
            f"Esta fase caería dentro de la fase abierta que empieza el {closing[0].start_date.strftime('%d/%m/%Y')}. "
            "Ponle antes una fecha de fin a esa fase (Editar) y añade esta y la siguiente.",
            f"This phase would fall inside the open phase that starts on {closing[0].start_date.isoformat()}. "
            "Give that phase an end date first (Edit) and then add this one and the next."), code="phase_inside_open")
    _ensure_no_overlap(rows, body, closing)
    for p in closing:  # abrir una fase cierra la anterior, que seguía abierta
        p.end_date = body.start_date - timedelta(days=1)
    telework_repository.add_phase(db, TeleworkPhase(**body.model_dump()))
    db.commit()
    return state(db)


def update_phase(db: Session, phase_id: int, body: PhaseIn) -> dict:
    """Cambia una fase ya creada. No cierra ni mueve las demás: si se solapa con otra, se rechaza."""
    row = telework_repository.get_phase(db, phase_id)
    if not row:
        raise AppError(404, tr("Fase no encontrada", "Phase not found"))
    _ensure_no_overlap(telework_repository.list_phases(db), body, [], ignore=phase_id)
    for field, value in body.model_dump().items():
        setattr(row, field, value)
    db.commit()
    return state(db)


def delete_phase(db: Session, phase_id: int) -> dict:
    row = telework_repository.get_phase(db, phase_id)
    if not row:
        raise AppError(404, tr("Fase no encontrada", "Phase not found"))
    telework_repository.delete_phase(db, row)
    db.commit()
    return state(db)


def save_thresholds(db: Session, body: ThresholdsIn) -> dict:
    setting_repository.write(db, "telework", body.model_dump())
    db.commit()
    return state(db)
