from datetime import date

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.constants.validation import ATTENDANCE_MAX_BYTES
from app.controllers.dependencies import current_user, read_limited
from app.database.session import get_db
from app.schemas.attendance import DayEdit, LabelIn, ResolveIn, SegmentIn, ValidateIn
from app.services import attendance_service

router = APIRouter(prefix="/api/attendance", dependencies=[Depends(current_user)])


@router.get("/months")
def list_months(db: Session = Depends(get_db)):
    return attendance_service.list_months(db)


@router.post("/import")
async def import_pdf(request: Request, provider: str = "sesame", year: int | None = Query(default=None, ge=2000, le=2100), db: Session = Depends(get_db)):
    """Un PDF por llamada, como cuerpo de la petición (sin dependencia de formularios multipart)."""
    return attendance_service.import_pdf(db, provider, await read_limited(request, ATTENDANCE_MAX_BYTES), year)


@router.get("/months/{month_id}")
def month_detail(month_id: int, db: Session = Depends(get_db)):
    return attendance_service.month_detail(db, month_id)


@router.get("/labels")
def labels(db: Session = Depends(get_db)):
    return attendance_service.labels(db)


@router.put("/labels")
def classify_label(body: LabelIn, db: Session = Depends(get_db)):
    return attendance_service.classify_label(db, body)


@router.get("/missing")
def missing_months(db: Session = Depends(get_db)):
    return attendance_service.missing_months(db)


@router.patch("/months/{month_id}/days/{day}")
def edit_day(month_id: int, day: date, body: DayEdit, db: Session = Depends(get_db)):
    return attendance_service.edit_day(db, month_id, day, body)


@router.patch("/months/{month_id}/segments/{segment_id}")
def edit_segment(month_id: int, segment_id: int, body: SegmentIn, db: Session = Depends(get_db)):
    return attendance_service.edit_segment(db, month_id, segment_id, body)


@router.post("/months/{month_id}/resolve")
def resolve_possible(month_id: int, body: ResolveIn, db: Session = Depends(get_db)):
    return attendance_service.resolve_possible(db, month_id, body)


@router.post("/months/{month_id}/validate")
def validate_month(month_id: int, body: ValidateIn | None = None, db: Session = Depends(get_db)):
    return attendance_service.validate(db, month_id, body)


@router.delete("/months/{month_id}")
def discard_month(month_id: int, db: Session = Depends(get_db)):
    attendance_service.discard(db, month_id)
    return {"ok": True}
