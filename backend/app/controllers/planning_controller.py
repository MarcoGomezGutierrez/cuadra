from datetime import date

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.constants.validation import MONTH_PATTERN
from app.controllers.dependencies import current_user
from app.database.session import get_db
from app.schemas.settings import BalanceAdjustment
from app.services import planning_service, settings_service, sync_service
from app.utils import dates

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])


@router.get("/planning/week")
def week(day: date | None = None, db: Session = Depends(get_db)):
    return planning_service.week(db, day, dates.today())


@router.get("/planning/report")
def report(start: date, end: date, db: Session = Depends(get_db)):
    return planning_service.report(db, start, end, dates.today())


@router.put("/planning/balance-adjustments/{month}")
def put_balance_adjustment(body: BalanceAdjustment, month: str = Path(pattern=MONTH_PATTERN),
                           db: Session = Depends(get_db)):
    settings_service.save_balance_adjustment(db, month, body)
    return {"ok": True}


@router.put("/planning/sesame-adjustments/{month}")
def put_sesame_adjustment(body: BalanceAdjustment, month: str = Path(pattern=MONTH_PATTERN),
                          db: Session = Depends(get_db)):
    settings_service.save_balance_adjustment(db, month, body, key="sesame_check")
    return {"ok": True}


@router.post("/sync")
def start_sync(db: Session = Depends(get_db)):
    return sync_service.start(db, dates.today())


@router.delete("/sync")
def cancel_sync():
    return sync_service.cancel()


@router.get("/sync")
def sync_status():
    return sync_service.status()
