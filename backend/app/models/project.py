from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    color: Mapped[str] = mapped_column(String(7), default="#0f6fff")
    active: Mapped[bool] = mapped_column(default=True)
    sources: Mapped[list["Source"]] = relationship(cascade="all, delete-orphan", order_by="Source.id")
    phases: Mapped[list["Phase"]] = relationship(cascade="all, delete-orphan", order_by="Phase.start_date")


class Source(Base):
    """De dónde salen las horas de un proyecto: proyecto Jira, board, épica, incidencia o JQL."""

    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("kind", "value"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(10))
    value: Mapped[str] = mapped_column(String(500))


class Phase(Base):
    __tablename__ = "phases"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    start_date: Mapped[date]
    end_date: Mapped[date | None]
    percent: Mapped[float]
