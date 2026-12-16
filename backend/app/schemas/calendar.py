from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.constants.validation import ICS_MAX_BYTES
from app.utils.i18n import tr


class PeriodIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    start_date: date
    end_date: date
    minutes_per_day: int = Field(ge=0, le=960)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date or (self.end_date - self.start_date).days > 370:
            raise ValueError(tr("Rango de fechas no válido", "Invalid date range"))
        return self


class DaysOffIn(BaseModel):
    start_date: date
    end_date: date
    kind: Literal["holiday", "vacation", "absence", "compensation"]
    name: str = Field(default="", max_length=120)
    fraction: Literal[0.5, 1.0] = 1.0

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date or (self.end_date - self.start_date).days > 370:
            raise ValueError(tr("Rango de fechas no válido", "Invalid date range"))
        return self


class CalendarImport(BaseModel):
    url: str = Field(default="", max_length=2000)
    content: str = Field(default="", max_length=ICS_MAX_BYTES)
    keywords: list[str] = Field(min_length=1, max_length=20)
