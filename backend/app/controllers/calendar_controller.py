from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers.dependencies import current_user
from app.database.session import get_db
from app.schemas.calendar import CalendarImport, DaysOffIn, PeriodIn
from app.services import calendar_service

router = APIRouter(prefix="/api/calendar", dependencies=[Depends(current_user)])


@router.get("")
def get_calendar(db: Session = Depends(get_db)):
    return calendar_service.current(db)


@router.post("/periods")
def add_period(body: PeriodIn, db: Session = Depends(get_db)):
    return calendar_service.add_period(db, body)


@router.delete("/periods/{period_id}")
def delete_period(period_id: int, db: Session = Depends(get_db)):
    return calendar_service.delete_period(db, period_id)


@router.post("/days-off")
def add_days_off(body: DaysOffIn, db: Session = Depends(get_db)):
    return calendar_service.add_days_off(db, body)


@router.delete("/days-off/{day_id}")
def delete_day_off(day_id: int, db: Session = Depends(get_db)):
    return calendar_service.delete_day_off(db, day_id)


@router.post("/import")
def import_calendar(body: CalendarImport, db: Session = Depends(get_db)):
    return calendar_service.import_ics(db, body)
