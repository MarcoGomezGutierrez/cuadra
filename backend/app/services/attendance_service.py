"""Importar fichajes de un proveedor, revisarlos como borrador y validarlos."""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.constants.validation import ATTENDANCE_MAX_BYTES
from app.exceptions import AppError
from app.integrations.attendance import ParsedMonth, importer_for
from app.models import AttendanceDay, AttendanceMonth, AttendanceSegment, DayOff
from app.repository import (
    attendance_repository,
    calendar_repository,
    worklog_repository,
)
from app.schemas.attendance import DayEdit, LabelIn, ResolveIn, SegmentIn, ValidateIn
from app.services import attendance_comparison as compare
from app.services import attendance_engine
from app.utils import dates
from app.utils.i18n import tr


def clock(value) -> str | None:
    return value.strftime("%H:%M") if value else None


def build_month(parsed: ParsedMonth, known: dict[str, str]) -> AttendanceMonth:
    open_days = [d for d in parsed.days if d.open]
    month = AttendanceMonth(
        provider=parsed.provider, month=parsed.month, status="draft", period_start=parsed.period_start,
        period_end=parsed.period_end, generated_at=parsed.generated_at, theoretical_minutes=parsed.theoretical,
        worked_minutes=parsed.worked, balance_minutes=parsed.balance, accumulated_minutes=parsed.accumulated,
        accumulated_since=parsed.accumulated_since, balance_reliable=not open_days,
        open_theoretical_minutes=sum(d.theoretical for d in open_days))
    for d in parsed.days:
        classes = [attendance_engine.classify_segment(s.label, s.mode, known) for s in d.segments]
        minutes = attendance_engine.day_minutes(d, classes)
        month.days.append(AttendanceDay(
            day=d.day, kind=d.kind, worked_minutes=d.worked, theoretical_minutes=d.theoretical, first_in=d.first_in,
            last_out=d.last_out, mode=d.mode, open=d.open, telework_minutes=minutes.telework,
            onsite_minutes=minutes.onsite, possible_telework_minutes=minutes.possible_telework,
            segments=[AttendanceSegment(label=s.label, start=s.start, end=s.end, minutes=s.minutes, mode=s.mode,
                                        classification=c) for s, c in zip(d.segments, classes, strict=True)]))
    return month


def is_unclassified(d: AttendanceDay) -> bool:
    """Día con horas trabajadas pero sin modo ni fichajes: no cuenta como presencial ni teletrabajo."""
    split = d.onsite_minutes + d.telework_minutes + d.possible_telework_minutes
    return d.kind == "none" and not d.open and d.worked_minutes > 0 and split == 0


def summary(row: AttendanceMonth) -> dict:
    counted = [d for d in row.days if not d.open]
    return {
        "id": row.id, "provider": row.provider, "month": row.month, "status": row.status,
        "period_start": row.period_start, "period_end": row.period_end, "generated_at": row.generated_at,
        "theoretical": row.theoretical_minutes, "worked": row.worked_minutes, "balance": row.balance_minutes,
        "accumulated": row.accumulated_minutes,
        # con un día abierto, el proveedor cuenta su tiempo teórico como falta: se suma para corregirlo
        "accumulated_adjusted": row.accumulated_minutes + row.open_theoretical_minutes,
        "balance_reliable": row.balance_reliable,
        "days": len(counted), "open_days": len(row.days) - len(counted),
        "holidays": sum(d.kind == "holiday" for d in row.days), "vacations": sum(d.kind == "vacation" for d in row.days),
        "company_days": sum(d.kind == "company_day" for d in row.days), "strikes": sum(d.kind == "strike" for d in row.days),
        "telework": sum(d.telework_minutes for d in row.days), "onsite": sum(d.onsite_minutes for d in row.days),
        "possible_telework": sum(d.possible_telework_minutes for d in row.days),
        "pending_days": sum(1 for d in row.days if d.possible_telework_minutes),
        "unclassified_days": sum(is_unclassified(d) for d in row.days),
    }


def day_dict(d: AttendanceDay) -> dict:
    return {
        "day": d.day, "kind": d.kind, "worked": d.worked_minutes, "theoretical": d.theoretical_minutes,
        "first_in": clock(d.first_in), "last_out": clock(d.last_out), "mode": d.mode, "open": d.open,
        "telework": d.telework_minutes, "onsite": d.onsite_minutes, "possible_telework": d.possible_telework_minutes, "edited": d.edited,
        "unclassified": is_unclassified(d),
        "segments": [{"id": s.id, "label": s.label, "start": clock(s.start), "end": clock(s.end), "minutes": s.minutes,
                      "mode": s.mode, "classification": s.classification} for s in d.segments],
    }


def known_labels(db: Session, provider: str) -> dict[str, str]:
    return {label.label: label.classification for label in attendance_repository.list_labels(db, provider)}


def labels(db: Session, provider: str = "sesame") -> dict:
    """Tipos de fichaje que el diccionario no reconoce (hay que preguntar al usuario) y los que ya clasificó."""
    unknown: dict[str, dict] = {}
    for seg in attendance_repository.segments_of_provider(db, provider):
        if seg.classification == "unknown" and seg.label.strip():
            item = unknown.setdefault(attendance_engine.label_key(seg.label), {"label": seg.label, "segments": 0})
            item["segments"] += 1
    return {"unknown": sorted(unknown.values(), key=lambda i: i["label"]),
            "known": [{"label": k, "classification": c} for k, c in sorted(known_labels(db, provider).items())]}


def segment_minutes(day: AttendanceDay):
    return attendance_engine.minutes_from_parts([(s.label, s.mode, s.minutes, s.classification) for s in day.segments])


def apply_segments(day: AttendanceDay) -> None:
    """El reparto del día sale de la clasificación de sus fichajes."""
    minutes = segment_minutes(day)
    day.telework_minutes, day.onsite_minutes = minutes.telework, minutes.onsite
    day.possible_telework_minutes = minutes.possible_telework


def classify_label(db: Session, body: LabelIn, provider: str = "sesame") -> dict:
    """Guarda la clasificación y la aplica a los tramos ya importados (salvo en días editados a mano)."""
    key = attendance_engine.label_key(body.label)
    attendance_repository.save_label(db, provider, key, body.classification)
    touched = {}
    for seg in attendance_repository.segments_of_provider(db, provider):
        if attendance_engine.label_key(seg.label) == key and not seg.day.edited:  # un día editado a mano conserva sus tramos y su reparto
            seg.classification = body.classification
            touched[seg.day_id] = seg.day
    for day in touched.values():
        apply_segments(day)
    db.commit()
    return labels(db, provider)


def import_pdf(db: Session, provider: str, data: bytes, year: int | None = None) -> dict:
    """Lee un PDF y lo guarda como borrador del mes que trae. Si ya hay un borrador más reciente, lo conserva."""
    if len(data) > ATTENDANCE_MAX_BYTES:
        raise AppError(413, tr("El PDF es demasiado grande", "The PDF is too large"))
    parsed = importer_for(provider).parse(data, year)
    existing = attendance_repository.find_month(db, provider, parsed.month, "draft")
    if existing and existing.generated_at and parsed.generated_at and existing.generated_at > parsed.generated_at:
        return {**summary(existing), "ignored": True}  # mismo mes dos veces: se queda la generación más reciente
    if existing:
        attendance_repository.delete_month(db, existing)
    row = build_month(parsed, known_labels(db, provider))
    attendance_repository.add_month(db, row)
    db.commit()
    validated = attendance_repository.find_month(db, provider, parsed.month, "validated")
    older = bool(validated and validated.generated_at and parsed.generated_at and validated.generated_at > parsed.generated_at)
    return {**summary(row), "ignored": False, "replaces_validated": validated is not None, "older_than_validated": older}


def list_months(db: Session) -> list[dict]:
    return [summary(row) for row in attendance_repository.list_months(db)]


def find(db: Session, month_id: int) -> AttendanceMonth:
    row = attendance_repository.get_month(db, month_id)
    if not row:
        raise AppError(404, tr("Mes no encontrado", "Month not found"))
    return row


def calendar_rows(db: Session, row: AttendanceMonth) -> list[compare.CalendarRow]:
    off = {d.day: (d.kind, d.origin) for d in calendar_repository.days_off_between(db, row.period_start, row.period_end)}
    return compare.calendar_rows([(d.day, d.kind) for d in row.days], off, row.provider)


def period_days(row: AttendanceMonth):
    day = row.period_start
    while day <= row.period_end:
        yield day
        day += timedelta(days=1)


def month_detail(db: Session, month_id: int) -> dict:
    row = find(db, month_id)
    jira = worklog_repository.minutes_by_day(db, row.period_start, row.period_end)
    by_day = {d.day: d for d in row.days}
    previous = attendance_repository.find_month(db, row.provider, row.month, "validated") if row.status == "draft" else None
    week_input = [(day, by_day[day].worked_minutes if day in by_day else 0, by_day[day].theoretical_minutes if day in by_day else 0,
                   jira.get(day, 0)) for day in period_days(row) if not (day in by_day and by_day[day].open)]
    return {
        **summary(row),
        "day_rows": [{**day_dict(d), "jira": jira.get(d.day, 0)} for d in row.days],
        "weeks": compare.weekly(week_input),
        "jira_total": sum(item[3] for item in week_input),
        "calendar": [{"day": r.day, "imported": r.imported, "manual": r.manual, "manual_origin": r.manual_origin,
                      "state": r.state, "default": r.default} for r in calendar_rows(db, row)],
        "changes": compare.day_changes(
            {d.day: (d.kind, d.worked_minutes, d.theoretical_minutes) for d in previous.days} if previous else {},
            {d.day: (d.kind, d.worked_minutes, d.theoretical_minutes) for d in row.days}) if previous else [],
    }


def change_segments(day: AttendanceDay, changes: list[tuple[AttendanceSegment, SegmentIn]]) -> int:
    """Aplica los cambios a los fichajes del día y devuelve cuántos minutos suman de más (o de menos)."""
    delta = 0
    for segment, body in changes:
        before = segment.minutes
        if body.classification:
            segment.classification = body.classification
        if body.start:
            segment.start, segment.end = body.start, body.end
            segment.minutes = (body.end.hour - body.start.hour) * 60 + body.end.minute - body.start.minute
        elif body.minutes is not None:
            segment.minutes = body.minutes
        delta += segment.minutes - before
    if any(body.start for _, body in changes):
        day.first_in = min(s.start for s in day.segments if s.start)
        day.last_out = max(s.end for s in day.segments if s.end)
    return delta


def edit_day(db: Session, month_id: int, day: date, body: DayEdit) -> dict:
    row = find(db, month_id)
    target = next((d for d in row.days if d.day == day), None)
    if not target:
        raise AppError(404, tr("Día no encontrado", "Day not found"))
    before = (target.worked_minutes, target.theoretical_minutes)
    was_open = target.open
    theoretical = target.theoretical_minutes if body.theoretical is None else body.theoretical
    target.kind = body.kind
    if body.kind == "none" and body.segments:
        by_id = {s.id: s for s in target.segments}
        if any(c.id not in by_id for c in body.segments):
            raise AppError(404, tr("Fichaje no encontrado", "Clock-in not found"))
        target.theoretical_minutes = theoretical
        target.worked_minutes += change_segments(target, [(by_id[c.id], c) for c in body.segments])
        apply_segments(target)
    elif body.kind == "none":
        target.worked_minutes, target.theoretical_minutes = body.worked, theoretical
        target.telework_minutes, target.onsite_minutes = body.telework, body.onsite
        target.open = target.open and body.worked == 0
        if target.segments and (body.telework, body.onsite, body.possible) != (
                segment_minutes(target).telework, segment_minutes(target).onsite, segment_minutes(target).possible_telework):
            target.segments.clear()  # el reparto escrito a mano ya no coincide con los fichajes: manda lo escrito
    else:  # un día libre no tiene horas ni tramos
        target.worked_minutes = target.theoretical_minutes = target.telework_minutes = target.onsite_minutes = 0
        target.open = False
        target.first_in = target.last_out = None
        target.segments.clear()
    if not body.segments:
        target.possible_telework_minutes = body.possible if body.kind == "none" else 0
    target.edited = True
    shift_totals(row, target.worked_minutes - before[0], target.theoretical_minutes - before[1])
    settle_open_days(row, target, before[1] if was_open else 0)
    if row.status == "validated":
        relink_day(db, row.provider, target)
    db.commit()
    return month_detail(db, month_id)


def edit_segment(db: Session, month_id: int, segment_id: int, body: SegmentIn) -> dict:
    """Cambia el tipo o el horario de un fichaje y recalcula el día; el día queda editado."""
    row = find(db, month_id)
    day = next((d for d in row.days if any(s.id == segment_id for s in d.segments)), None)
    if not day:
        raise AppError(404, tr("Fichaje no encontrado", "Clock-in not found"))
    delta = change_segments(day, [(next(s for s in day.segments if s.id == segment_id), body)])
    day.worked_minutes += delta
    shift_totals(row, delta, 0)
    apply_segments(day)
    day.edited = True
    db.commit()
    return month_detail(db, month_id)


def resolve_possible(db: Session, month_id: int, body: ResolveIn) -> dict:
    """El posible teletrabajo pasa a teletrabajo o a presencial, en un día o en todo el mes."""
    row = find(db, month_id)
    pending = [d for d in row.days if d.possible_telework_minutes and (body.day is None or d.day == body.day)]
    if body.day and not pending:
        raise AppError(404, tr("Ese día no tiene teletrabajo por confirmar", "That day has no telework to confirm"))
    for d in pending:
        if body.choice == "telework":
            d.telework_minutes += d.possible_telework_minutes
        else:
            d.onsite_minutes += d.possible_telework_minutes
        d.possible_telework_minutes = 0
        d.edited = True
    db.commit()
    return month_detail(db, month_id)


def shift_totals(row: AttendanceMonth, worked_delta: int, theoretical_delta: int) -> None:
    """Un día editado mueve los totales del mes solo en lo que cambió (los totales del PDF van redondeados)."""
    balance_delta = worked_delta - theoretical_delta
    row.worked_minutes += worked_delta
    row.theoretical_minutes += theoretical_delta
    row.balance_minutes += balance_delta
    row.accumulated_minutes += balance_delta


def settle_open_days(row: AttendanceMonth, day: AttendanceDay, open_theoretical_before: int) -> None:
    """El tiempo teórico de los días abiertos se suma aparte al acumulado (el proveedor lo cuenta como falta). Un día editado
    que se cierra, o cuyo teórico cambia, deja de aportar lo que aportaba; sin días abiertos el balance vuelve a ser fiable."""
    row.open_theoretical_minutes += (day.theoretical_minutes if day.open else 0) - open_theoretical_before
    row.balance_reliable = not any(d.open for d in row.days)


def set_day_off(db: Session, day: date, kind: str, provider: str, name: str = "") -> None:
    existing = calendar_repository.get_day_off(db, day) or DayOff(day=day, name="", fraction=1.0)
    if existing.kind != kind:
        existing.name = ""
    existing.name = existing.name or name  # un nombre que ya tenía el día se respeta
    existing.kind, existing.fraction, existing.origin = kind, 1.0, provider
    calendar_repository.add_day_off(db, existing)


def relink_day(db: Session, provider: str, day: AttendanceDay) -> None:
    """Un día de un mes ya validado cambia: el calendario sigue lo que dice el fichaje, solo en ese día."""
    kind = compare.DAY_OFF_KIND.get(day.kind)
    existing = calendar_repository.get_day_off(db, day.day)
    if kind and existing and existing.origin != provider:  # lo puesto a mano sigue siendo suyo: cambia el tipo, no el origen ni el nombre
        existing.kind = kind
        calendar_repository.add_day_off(db, existing)
        return
    if kind:
        set_day_off(db, day.day, kind, provider, compare.DAY_OFF_NAME.get(day.kind, ""))
        return
    if existing and existing.origin == provider:  # lo puesto a mano no se toca
        calendar_repository.delete_day_off(db, existing.id)


def apply_to_calendar(db: Session, row: AttendanceMonth, choices: dict[date, str]) -> None:
    plan = compare.plan_calendar(calendar_rows(db, row), choices)
    names = {d.day: compare.DAY_OFF_NAME[d.kind] for d in row.days if d.kind in compare.DAY_OFF_NAME}
    for day, kind in plan.upserts:
        set_day_off(db, day, kind, row.provider, names.get(day, ""))
    for day in plan.deletes:
        existing = calendar_repository.get_day_off(db, day)
        if existing:
            calendar_repository.delete_day_off(db, existing.id)


def missing_months(db: Session) -> list[str]:
    loaded = {m.month for m in attendance_repository.list_months(db)}
    return compare.missing_months(dates.today(), loaded)


def validate(db: Session, month_id: int, body: ValidateIn | None = None) -> dict:
    """Valida el borrador y aplica al calendario lo elegido en cada diferencia (por defecto, lo que dice el PDF)."""
    row = find(db, month_id)
    if row.status != "draft":
        raise AppError(409, tr("Este mes ya está validado", "This month is already validated"))
    previous = attendance_repository.find_month(db, row.provider, row.month, "validated")
    if previous:
        attendance_repository.delete_month(db, previous)  # la nueva versión sustituye a la validada anterior
    apply_to_calendar(db, row, dict((body or ValidateIn()).choices))
    row.status = "validated"
    db.commit()
    return summary(row)


def discard(db: Session, month_id: int) -> None:
    attendance_repository.delete_month(db, find(db, month_id))
    db.commit()
