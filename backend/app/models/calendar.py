from datetime import date

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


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
    kind: Mapped[str] = mapped_column(String(12))  # holiday | vacation | absence | compensation
    name: Mapped[str] = mapped_column(String(120), default="")
    fraction: Mapped[float] = mapped_column(default=1.0)
    origin: Mapped[str] = mapped_column(String(10), default="manual")  # manual | calendar | id del proveedor (sesame)
