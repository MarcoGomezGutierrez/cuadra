from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import DayOff, SpecialPeriod


def list_periods(db: Session) -> list[SpecialPeriod]:
    return list(db.scalars(select(SpecialPeriod).order_by(SpecialPeriod.start_date)))


def find_overlapping_period(db: Session, start: date, end: date) -> SpecialPeriod | None:
    return db.scalars(select(SpecialPeriod).where(SpecialPeriod.start_date <= end, SpecialPeriod.end_date >= start)).first()


def add_period(db: Session, period: SpecialPeriod) -> None:
    db.add(period)


def delete_period(db: Session, period_id: int) -> None:
    db.execute(delete(SpecialPeriod).where(SpecialPeriod.id == period_id))


def list_days_off(db: Session, ordered: bool = False) -> list[DayOff]:
    query = select(DayOff).order_by(DayOff.day) if ordered else select(DayOff)
    return list(db.scalars(query))


def get_day_off(db: Session, day: date) -> DayOff | None:
    return db.scalars(select(DayOff).where(DayOff.day == day)).first()


def add_day_off(db: Session, row: DayOff) -> None:
    db.add(row)


def delete_day_off(db: Session, day_id: int) -> None:
    db.execute(delete(DayOff).where(DayOff.id == day_id))


def delete_days_off_by_origin(db: Session, origin: str) -> None:
    db.execute(delete(DayOff).where(DayOff.origin == origin))


def days_with_day_off(db: Session) -> set[date]:
    return set(db.scalars(select(DayOff.day)))


def days_off_between(db: Session, start: date, end: date) -> list[DayOff]:
    return list(db.scalars(select(DayOff).where(DayOff.day >= start, DayOff.day <= end)))
