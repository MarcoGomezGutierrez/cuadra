from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers.dependencies import current_user
from app.database.session import get_db
from app.schemas.project import ProjectIn
from app.services import project_service
from app.utils import dates

router = APIRouter(prefix="/api/projects", dependencies=[Depends(current_user)])


@router.get("")
def list_projects(db: Session = Depends(get_db)):
    return project_service.list_all(db)


@router.post("")
def create_project(body: ProjectIn, db: Session = Depends(get_db)):
    return project_service.create(db, body)


@router.put("/{project_id}")
def update_project(project_id: int, body: ProjectIn, db: Session = Depends(get_db)):
    return project_service.update(db, project_id, body)


@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project_service.delete(db, project_id)
    return {"ok": True}


@router.get("/{project_id}/history")
def project_history(project_id: int, db: Session = Depends(get_db)):
    return project_service.history(db, project_id, dates.today())
