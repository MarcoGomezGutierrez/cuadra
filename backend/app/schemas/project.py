from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.constants.validation import COLOR_PATTERN
from app.utils.i18n import tr


class SourceIn(BaseModel):
    kind: Literal["project", "board", "epic", "issue", "jql"]
    value: str = Field(min_length=1, max_length=500)


class PhaseIn(BaseModel):
    start_date: date
    end_date: date | None = None
    percent: float = Field(gt=0, le=100)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError(tr("La fecha de fin es anterior a la de inicio", "The end date is before the start date"))
        if self.start_date.year < 2015 or (self.end_date and self.end_date.year > 2100):
            raise ValueError(tr("Fecha fuera de rango", "Date out of range"))
        return self


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    color: str = Field(pattern=COLOR_PATTERN)
    active: bool = True
    sources: list[SourceIn] = []
    phases: list[PhaseIn] = []

    @model_validator(mode="after")
    def no_overlap(self):
        ordered = sorted(self.phases, key=lambda p: p.start_date)
        for previous, following in zip(ordered, ordered[1:]):
            if previous.end_date is None or previous.end_date >= following.start_date:
                raise ValueError(tr("Las fases de un proyecto no pueden solaparse: cierra la anterior antes de abrir otra", "A project's phases cannot overlap: close the previous one before opening another"))
        return self
