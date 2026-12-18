from datetime import date, time
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.utils.i18n import tr


class SegmentIn(BaseModel):
    """Cambio de un fichaje concreto: su tipo y/o su horario (entrada y salida juntas) o su duración."""
    classification: Literal["telework", "onsite"] | None = None
    start: time | None = None
    end: time | None = None
    minutes: int | None = Field(default=None, ge=0, le=1440)

    @model_validator(mode="after")
    def something_valid_to_change(self):
        if (self.start is None) != (self.end is None):
            raise ValueError(tr("La entrada y la salida se cambian juntas", "In and out times are changed together"))
        if self.start and self.end and self.end <= self.start:
            raise ValueError(tr("La salida debe ser posterior a la entrada", "The out time must be after the in time"))
        if self.classification is None and self.start is None and self.minutes is None:
            raise ValueError(tr("No hay nada que cambiar", "Nothing to change"))
        return self


class SegmentChange(SegmentIn):
    """Cambio de un fichaje dentro de la edición de un día."""
    id: int


class DayEdit(BaseModel):
    kind: Literal["none", "holiday", "vacation", "company_day", "strike"]
    worked: int = Field(default=0, ge=0, le=1440)       # minutos
    theoretical: int | None = Field(default=None, ge=0, le=1440)   # sin indicar, se queda el que tiene el día
    telework: int = Field(default=0, ge=0, le=1440)
    onsite: int = Field(default=0, ge=0, le=1440)
    possible: int = Field(default=0, ge=0, le=1440)     # teletrabajo aún por confirmar
    segments: list[SegmentChange] = []                  # fichajes cambiados: mandan sobre el reparto escrito

    @model_validator(mode="after")
    def split_fits_in_the_day(self):
        if self.kind == "none" and self.telework + self.onsite + self.possible > self.worked:
            raise ValueError(tr("Presencial más teletrabajo no puede superar lo trabajado",
                                "Onsite plus telework cannot exceed the time worked"))
        return self


class ValidateIn(BaseModel):
    """Lado elegido para cada diferencia con el calendario: «imported» (el PDF) o «manual» (lo que ya había)."""
    choices: dict[date, Literal["imported", "manual"]] = {}


class ResolveIn(BaseModel):
    """Confirma el posible teletrabajo: de un día o, sin día, de todo el mes."""
    choice: Literal["telework", "onsite"]
    day: date | None = None


class LabelIn(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    classification: Literal["telework", "onsite"]
