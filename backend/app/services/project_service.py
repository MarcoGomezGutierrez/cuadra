"""Proyectos con sus orígenes de horas y sus fases."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import AppError
from app.integrations import jira_client
from app.models import Phase, Project, Source
from app.repository import project_repository, worklog_repository
from app.schemas.project import ProjectIn
from app.services import planning_service
from app.utils.i18n import tr


def to_dict(p: Project) -> dict:
    return {"id": p.id, "name": p.name, "color": p.color, "active": p.active,
            "sources": [{"kind": s.kind, "value": s.value} for s in p.sources],
            "phases": [{"start_date": f.start_date.isoformat(), "end_date": f.end_date and f.end_date.isoformat(),
                        "percent": f.percent} for f in p.phases]}


def find(db: Session, project_id: int) -> Project:
    project = project_repository.get(db, project_id)
    if not project:
        raise AppError(404, tr("Proyecto no encontrado", "Project not found"))
    return project


def list_all(db: Session) -> list[dict]:
    return [to_dict(p) for p in project_repository.list_by_name(db)]


def save(db: Session, project: Project, body: ProjectIn) -> dict:
    sources = {(s.kind, jira_client.parse_source(s.kind, s.value)) for s in body.sources}
    for kind, value in sources:
        clash = project_repository.find_source(db, kind, value)
        if clash and clash.project_id != project.id:
            raise AppError(409, tr(f"El origen {kind} '{value}' ya está en otro proyecto", f"The {kind} source '{value}' already belongs to another project"))
    project.name, project.color, project.active = body.name.strip(), body.color, body.active
    project.sources.clear()
    project.phases.clear()
    project_repository.add(db, project)
    try:
        db.flush()
        project.sources.extend(Source(kind=k, value=v) for k, v in sorted(sources))
        project.phases.extend(Phase(**f.model_dump()) for f in body.phases)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, tr("Ya existe un proyecto con ese nombre", "A project with that name already exists")) from exc
    db.refresh(project)
    return to_dict(project)


def create(db: Session, body: ProjectIn) -> dict:
    return save(db, Project(), body)


def update(db: Session, project_id: int, body: ProjectIn) -> dict:
    return save(db, find(db, project_id), body)


def delete(db: Session, project_id: int) -> None:
    project = find(db, project_id)
    worklog_repository.unassign_project(db, project_id)
    project_repository.delete(db, project)
    db.commit()


def history(db: Session, project_id: int, today) -> dict:
    return planning_service.Snapshot(db).history(find(db, project_id), today)
