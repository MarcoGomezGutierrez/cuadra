"""Calendario laboral: periodos especiales (jornada reducida), festivos, vacaciones y ausencias."""
from datetime import timedelta

from sqlalchemy.orm import Session

from app.exceptions import AppError
from app.integrations import ics_client
from app.models import DayOff, SpecialPeriod
from app.repository import calendar_repository as calendar
from app.repository import setting_repository as settings
from app.schemas.calendar import CalendarImport, DaysOffIn, PeriodIn
from app.utils import crypto
from app.utils.i18n import tr


def current(db: Session) -> dict:
    return {
        "periods": [{"id": s.id, "name": s.name, "start_date": s.start_date.isoformat(),
                     "end_date": s.end_date.isoformat(), "minutes_per_day": s.minutes_per_day}
                    for s in calendar.list_periods(db)],
        "days_off": [{"id": d.id, "day": d.day.isoformat(), "kind": d.kind, "name": d.name,
                      "fraction": d.fraction, "origin": d.origin}
                     for d in calendar.list_days_off(db, ordered=True)],
    }


def add_period(db: Session, body: PeriodIn) -> dict:
    overlap = calendar.find_overlapping_period(db, body.start_date, body.end_date)
    if overlap:
        raise AppError(409, tr(f"Se solapa con el periodo '{overlap.name}'", f"It overlaps with the period '{overlap.name}'"))
    calendar.add_period(db, SpecialPeriod(**body.model_dump()))
    db.commit()
    return current(db)


def delete_period(db: Session, period_id: int) -> dict:
    calendar.delete_period(db, period_id)
    db.commit()
    return current(db)


def add_days_off(db: Session, body: DaysOffIn) -> dict:
    day = body.start_date
    while day <= body.end_date:
        if day.weekday() < 5:
            row = calendar.get_day_off(db, day) or DayOff(day=day)
            row.kind, row.name, row.fraction, row.origin = body.kind, body.name, body.fraction, "manual"
            calendar.add_day_off(db, row)
        day += timedelta(days=1)
    db.commit()
    return current(db)


def delete_day_off(db: Session, day_id: int) -> dict:
    calendar.delete_day_off(db, day_id)
    db.commit()
    return current(db)


def import_ics(db: Session, body: CalendarImport) -> dict:
    stored = settings.read(db, "calendar")["url"]
    url = body.url.strip() or (crypto.decrypt(stored) if stored and not body.content else "")
    if not url and not body.content:
        raise AppError(422, tr("Indica un enlace ICS o sube un fichero .ics", "Provide an ICS link or upload an .ics file"))
    found = ics_client.days_off(body.content or ics_client.download(url), body.keywords)
    # Sustituye lo importado antes; lo introducido a mano manda.
    calendar.delete_days_off_by_origin(db, "calendar")
    manual = calendar.days_with_day_off(db)
    added = 0
    for day, (kind, name) in found.items():
        if day.weekday() < 5 and day not in manual:
            calendar.add_day_off(db, DayOff(day=day, kind=kind, name=name, origin="calendar"))
            added += 1
    changes: dict = {"keywords": body.keywords}
    if url and not body.content:
        changes["url"] = crypto.encrypt(ics_client.check_url(url))
    settings.write(db, "calendar", changes)
    db.commit()
    return {"imported": added, **current(db)}
