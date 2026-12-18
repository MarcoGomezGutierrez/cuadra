from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.constants.validation import COLOR_PATTERN
from app.utils.i18n import tr


class Workday(BaseModel):
    week_template: list[int] = Field(min_length=5, max_length=5)

    @model_validator(mode="after")
    def in_range(self):
        if any(not 0 <= m <= 960 for m in self.week_template):
            raise ValueError(tr("Cada día debe estar entre 0 y 16 horas", "Each day must be between 0 and 16 hours"))
        return self


class Planning(BaseModel):
    under_pct: int = Field(ge=0, le=100)
    max_shift_pct: int = Field(ge=0, le=100)
    max_extra_minutes: int = Field(ge=0, le=1200)


class Preferences(BaseModel):
    theme: Literal["light", "dark"]
    accent: str = Field(pattern=COLOR_PATTERN)
    sidebar: str = Field(pattern=COLOR_PATTERN)
    language: Literal["", "es", "en"] = ""  # vacío = el del navegador


class BalanceAdjustment(BaseModel):
    minutes: int = Field(ge=-20000, le=20000)  # 0 = quitar el ajuste
    note: str = Field(default="", max_length=200)


class SesameCheckIn(BaseModel):
    threshold_minutes: int = Field(ge=0, le=240)
    clockwork_url: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def web_address(self):
        self.clockwork_url = self.clockwork_url.strip()
        if self.clockwork_url and not self.clockwork_url.startswith("https://"):
            raise ValueError(tr("El enlace de Clockwork debe empezar por https://", "The Clockwork link must start with https://"))
        return self


class UpdatesIn(BaseModel):
    check_on_start: bool


class JiraIn(BaseModel):
    base_url: str
    email: str = Field(min_length=3, max_length=200)
    token: str = Field(default="", max_length=1000)  # vacío = conservar el guardado
