from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers.dependencies import current_user
from app.database.session import get_db
from app.services import update_service

router = APIRouter(prefix="/api/update", dependencies=[Depends(current_user)])


class CheckIn(BaseModel):
    manual: bool = False
    refresh: bool = False  # al abrir la aplicación: no se fía de la última respuesta guardada


class DismissIn(BaseModel):
    version: str


@router.get("")
def get_status(db: Session = Depends(get_db)):
    return update_service.status(db)


@router.get("/progress")
def get_progress():
    return update_service.progress()


@router.post("/check")
def post_check(body: CheckIn, db: Session = Depends(get_db)):
    return update_service.check(db, body.manual, body.refresh)


@router.post("/install", status_code=202)
def post_install(db: Session = Depends(get_db)):
    return update_service.install(db)


@router.post("/dismiss")
def post_dismiss(body: DismissIn, db: Session = Depends(get_db)):
    return update_service.dismiss(db, body.version)
