from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.utils.i18n import tr


class PhaseIn(BaseModel):
    start_date: date
    end_date: date | None = None
    percent: float = Field(ge=0, le=100)
    window_months: int = Field(default=3, ge=1, le=12)

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError(tr("El fin no puede ser anterior al inicio", "The end cannot be before the start"))
        return self


class ThresholdsIn(BaseModel):
    amber_margin: float = Field(ge=0, le=100)
    low_target_above: float = Field(ge=0, le=100)
    low_gap: float = Field(ge=0, le=100)
