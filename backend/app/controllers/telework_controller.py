from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers.dependencies import current_user
from app.database.session import get_db
from app.schemas.telework import PhaseIn, ThresholdsIn
from app.services import telework_service

router = APIRouter(prefix="/api/telework", dependencies=[Depends(current_user)])


@router.get("")
def telework(db: Session = Depends(get_db)):
    return telework_service.state(db)


@router.get("/range")
def telework_range(start: date, end: date, db: Session = Depends(get_db)):
    return telework_service.range_summary(db, start, end)


@router.post("/phases")
def add_phase(body: PhaseIn, db: Session = Depends(get_db)):
    return telework_service.add_phase(db, body)


@router.put("/phases/{phase_id}")
def update_phase(phase_id: int, body: PhaseIn, db: Session = Depends(get_db)):
    return telework_service.update_phase(db, phase_id, body)


@router.delete("/phases/{phase_id}")
def delete_phase(phase_id: int, db: Session = Depends(get_db)):
    return telework_service.delete_phase(db, phase_id)


@router.put("/thresholds")
def save_thresholds(body: ThresholdsIn, db: Session = Depends(get_db)):
    return telework_service.save_thresholds(db, body)
