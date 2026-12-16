from datetime import date

from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class TeleworkPhase(Base):
    """Objetivo de teletrabajo desde una fecha: porcentaje de las horas trabajadas en una ventana móvil."""
    __tablename__ = "telework_phases"
    id: Mapped[int] = mapped_column(primary_key=True)
    start_date: Mapped[date]
    end_date: Mapped[date | None]  # sin fin: vale hasta que otra fase la cierre
    percent: Mapped[float]
    window_months: Mapped[int] = mapped_column(default=3)
