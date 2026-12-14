from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project, Source


def get(db: Session, project_id: int) -> Project | None:
    return db.get(Project, project_id)


def list_by_name(db: Session) -> list[Project]:
    return list(db.scalars(select(Project).order_by(Project.name)))


def list_by_id(db: Session) -> list[Project]:
    return list(db.scalars(select(Project).order_by(Project.id)))


def find_source(db: Session, kind: str, value: str) -> Source | None:
    return db.scalars(select(Source).where(Source.kind == kind, Source.value == value)).first()


def issue_source_keys(projects: list[Project]) -> set[str]:
    return {s.value for p in projects for s in p.sources if s.kind == "issue"}


def add(db: Session, project: Project) -> Project:
    db.add(project)
    return project


def delete(db: Session, project: Project) -> None:
    db.delete(project)
