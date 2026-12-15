from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AttendanceDay,
    AttendanceLabel,
    AttendanceMonth,
    AttendanceSegment,
)


def list_months(db: Session) -> list[AttendanceMonth]:
    return list(db.scalars(select(AttendanceMonth).order_by(AttendanceMonth.month.desc(), AttendanceMonth.status)))


def get_month(db: Session, month_id: int) -> AttendanceMonth | None:
    return db.get(AttendanceMonth, month_id)


def find_month(db: Session, provider: str, month: str, status: str) -> AttendanceMonth | None:
    return db.scalars(select(AttendanceMonth).where(
        AttendanceMonth.provider == provider, AttendanceMonth.month == month, AttendanceMonth.status == status)).first()


def add_month(db: Session, row: AttendanceMonth) -> None:
    db.add(row)


def delete_month(db: Session, row: AttendanceMonth) -> None:
    db.delete(row)  # el ORM borra también sus días y tramos
    db.flush()


def validated_months_between(db: Session, start: date, end: date) -> list[AttendanceMonth]:
    return list(db.scalars(select(AttendanceMonth).where(
        AttendanceMonth.status == "validated", AttendanceMonth.period_start <= end, AttendanceMonth.period_end >= start)))


def validated_days_between(db: Session, start: date, end: date) -> list[AttendanceDay]:
    return list(db.scalars(select(AttendanceDay).join(AttendanceMonth).where(
        AttendanceMonth.status == "validated", AttendanceDay.day >= start, AttendanceDay.day <= end)))


def validated_month_keys(db: Session) -> set[str]:
    return set(db.scalars(select(AttendanceMonth.month).where(AttendanceMonth.status == "validated")))


def list_labels(db: Session, provider: str) -> list[AttendanceLabel]:
    return list(db.scalars(select(AttendanceLabel).where(AttendanceLabel.provider == provider).order_by(AttendanceLabel.label)))


def save_label(db: Session, provider: str, label: str, classification: str) -> None:
    row = db.scalars(select(AttendanceLabel).where(AttendanceLabel.provider == provider, AttendanceLabel.label == label)).first()
    if row:
        row.classification = classification
    else:
        db.add(AttendanceLabel(provider=provider, label=label, classification=classification))
    db.flush()


def segments_of_provider(db: Session, provider: str) -> list[AttendanceSegment]:
    return list(db.scalars(select(AttendanceSegment).join(AttendanceDay).join(AttendanceMonth).where(AttendanceMonth.provider == provider)))
