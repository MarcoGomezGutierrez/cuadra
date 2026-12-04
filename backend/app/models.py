from datetime import date, datetime

from sqlalchemy import JSON, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    password_hash: Mapped[str]
    # Cambiar la contraseña sube la versión e invalida las sesiones anteriores.
    session_version: Mapped[int] = mapped_column(default=1)


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)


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


class SpecialPeriod(Base):
    __tablename__ = "special_periods"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    start_date: Mapped[date]
    end_date: Mapped[date]
    minutes_per_day: Mapped[int]


class DayOff(Base):
    __tablename__ = "days_off"
    __table_args__ = (UniqueConstraint("day"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    day: Mapped[date]
    kind: Mapped[str] = mapped_column(String(10))  # holiday | vacation | absence
    name: Mapped[str] = mapped_column(String(120), default="")
    fraction: Mapped[float] = mapped_column(default=1.0)
    origin: Mapped[str] = mapped_column(String(10), default="manual")  # manual | calendar


class Worklog(Base):
    __tablename__ = "worklogs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    issue_key: Mapped[str] = mapped_column(String(40), index=True)
    issue_summary: Mapped[str] = mapped_column(String(500), default="")
    jira_project_key: Mapped[str] = mapped_column(String(40), default="")
    jira_project_name: Mapped[str] = mapped_column(String(200), default="")
    day: Mapped[date] = mapped_column(index=True)
    seconds: Mapped[int]
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"))


class SyncLog(Base):
    __tablename__ = "sync_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime]
    ok: Mapped[bool]
    message: Mapped[str] = mapped_column(String(1000))
