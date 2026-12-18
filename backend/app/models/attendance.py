"""Fichajes importados de una aplicación de control horario. Valen para cualquier proveedor (columna provider)."""
from datetime import date, datetime, time

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class AttendanceMonth(Base):
    """Un mes de un proveedor. Un borrador (draft) y un mes validado (validated) pueden convivir."""
    __tablename__ = "attendance_months"
    __table_args__ = (UniqueConstraint("provider", "month", "status"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(20))
    month: Mapped[str] = mapped_column(String(7))  # AAAA-MM
    status: Mapped[str] = mapped_column(String(10), default="draft")  # draft | validated
    period_start: Mapped[date]
    period_end: Mapped[date]
    generated_at: Mapped[datetime | None]
    theoretical_minutes: Mapped[int]
    worked_minutes: Mapped[int]
    balance_minutes: Mapped[int]
    accumulated_minutes: Mapped[int]  # saldo acumulado del año según el proveedor, aparte del nuestro
    accumulated_since: Mapped[date | None]
    balance_reliable: Mapped[bool] = mapped_column(default=True)  # false si hay un día abierto
    open_theoretical_minutes: Mapped[int] = mapped_column(default=0)  # tiempo teórico de los días abiertos
    days: Mapped[list["AttendanceDay"]] = relationship(
        cascade="all, delete-orphan", order_by="AttendanceDay.day", lazy="selectin")


class AttendanceDay(Base):
    __tablename__ = "attendance_days"
    __table_args__ = (UniqueConstraint("month_id", "day"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    month_id: Mapped[int] = mapped_column(ForeignKey("attendance_months.id", ondelete="CASCADE"))
    day: Mapped[date]
    kind: Mapped[str] = mapped_column(String(12), default="none")  # none | holiday | vacation | company_day | strike
    worked_minutes: Mapped[int] = mapped_column(default=0)
    theoretical_minutes: Mapped[int] = mapped_column(default=0)
    first_in: Mapped[time | None]
    last_out: Mapped[time | None]
    mode: Mapped[str | None] = mapped_column(String(10))  # onsite | web | other
    open: Mapped[bool] = mapped_column(default=False)
    telework_minutes: Mapped[int] = mapped_column(default=0)
    onsite_minutes: Mapped[int] = mapped_column(default=0)
    possible_telework_minutes: Mapped[int] = mapped_column(default=0)
    edited: Mapped[bool] = mapped_column(default=False)
    segments: Mapped[list["AttendanceSegment"]] = relationship(
        back_populates="day", cascade="all, delete-orphan", order_by="AttendanceSegment.id", lazy="selectin")


class AttendanceSegment(Base):
    __tablename__ = "attendance_segments"
    id: Mapped[int] = mapped_column(primary_key=True)
    day_id: Mapped[int] = mapped_column(ForeignKey("attendance_days.id", ondelete="CASCADE"))
    day: Mapped["AttendanceDay"] = relationship(back_populates="segments")
    label: Mapped[str] = mapped_column(String(100), default="")
    start: Mapped[time | None]
    end: Mapped[time | None]
    minutes: Mapped[int]
    mode: Mapped[str] = mapped_column(String(10), default="other")
    classification: Mapped[str] = mapped_column(String(10), default="unknown")  # telework | onsite | unknown


class AttendanceLabel(Base):
    """Tipo de fichaje (el texto de la empresa) que el usuario ha clasificado. El diccionario de serie no se guarda."""
    __tablename__ = "attendance_labels"
    __table_args__ = (UniqueConstraint("provider", "label"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(20))
    label: Mapped[str] = mapped_column(String(120))  # normalizado: minúsculas, sin tildes ni signos
    classification: Mapped[str] = mapped_column(String(10))  # telework | onsite
