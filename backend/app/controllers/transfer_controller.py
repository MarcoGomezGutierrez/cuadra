from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers.dependencies import current_user
from app.database.session import get_db
from app.schemas.transfer import ExportIn, ImportIn
from app.services import transfer_service

router = APIRouter(prefix="/api/transfer", dependencies=[Depends(current_user)])


@router.post("/export")
def export_file(body: ExportIn, db: Session = Depends(get_db)):
    return transfer_service.export_file(db, body)


@router.post("/inspect")
def inspect_file(body: ImportIn, db: Session = Depends(get_db)):
    return transfer_service.inspect(db, body)


@router.post("/import")
def import_file(body: ImportIn, db: Session = Depends(get_db)):
    return transfer_service.run_import(db, body)
