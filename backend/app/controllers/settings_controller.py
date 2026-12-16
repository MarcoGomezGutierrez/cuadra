from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers.dependencies import current_user
from app.database.session import get_db
from app.schemas.settings import JiraIn, Planning, Preferences, SesameCheckIn, Workday
from app.services import settings_service

router = APIRouter(prefix="/api/settings", dependencies=[Depends(current_user)])


@router.get("")
def get_settings(db: Session = Depends(get_db)):
    return settings_service.current(db)


@router.put("/workday")
def put_workday(body: Workday, db: Session = Depends(get_db)):
    return settings_service.save_workday(db, body)


@router.put("/planning")
def put_planning(body: Planning, db: Session = Depends(get_db)):
    return settings_service.save_planning(db, body)


@router.put("/preferences")
def put_preferences(body: Preferences, db: Session = Depends(get_db)):
    return settings_service.save_preferences(db, body)


@router.put("/jira")
def put_jira(body: JiraIn, db: Session = Depends(get_db)):
    return settings_service.save_jira(db, body)


@router.put("/sesame-check")
def put_sesame_check(body: SesameCheckIn, db: Session = Depends(get_db)):
    return settings_service.save_sesame_check(db, body)
