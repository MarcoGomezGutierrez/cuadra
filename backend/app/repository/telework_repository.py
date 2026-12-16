from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import TeleworkPhase


def list_phases(db: Session) -> list[TeleworkPhase]:
    return list(db.scalars(select(TeleworkPhase).order_by(TeleworkPhase.start_date, TeleworkPhase.id)))


def get_phase(db: Session, phase_id: int) -> TeleworkPhase | None:
    return db.get(TeleworkPhase, phase_id)


def add_phase(db: Session, row: TeleworkPhase) -> None:
    db.add(row)
    db.flush()


def delete_phase(db: Session, row: TeleworkPhase) -> None:
    db.delete(row)
    db.flush()
