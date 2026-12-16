from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import SyncLog, Worklog


def list_all(db: Session) -> list[Worklog]:
    return list(db.scalars(select(Worklog)))


def known_issue_keys(db: Session) -> set[str]:
    return set(db.scalars(select(Worklog.issue_key).distinct()))


def unassign_project(db: Session, project_id: int) -> None:
    for log in db.scalars(select(Worklog).where(Worklog.project_id == project_id)):
        log.project_id = None


def replace_all(db: Session, rows: list[Worklog]) -> None:
    db.execute(delete(Worklog))
    db.add_all(rows)


def last_sync(db: Session) -> SyncLog | None:
    return db.scalars(select(SyncLog).order_by(SyncLog.id.desc()).limit(1)).first()


def add_sync_log(db: Session, entry: SyncLog) -> None:
    db.add(entry)


def minutes_by_day(db: Session, start: date, end: date) -> dict[date, int]:
    rows = db.execute(select(Worklog.day, func.sum(Worklog.seconds)).where(Worklog.day >= start, Worklog.day <= end)
                      .group_by(Worklog.day))
    return {day: int(seconds) // 60 for day, seconds in rows}
