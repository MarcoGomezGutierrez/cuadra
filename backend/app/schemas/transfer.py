from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.constants.validation import TRANSFER_MAX_CHARS
from app.utils.i18n import tr


class ExportIn(BaseModel):
    password: str = Field(default="", max_length=200)  # vacía: el archivo no lleva los secretos

    @field_validator("password")
    @classmethod
    def long_enough(cls, value: str) -> str:
        if value and len(value) < 8:
            raise ValueError(tr("La contraseña del archivo necesita al menos 8 caracteres", "The file password needs at least 8 characters"))
        return value


class ImportIn(BaseModel):
    content: str = Field(min_length=2, max_length=TRANSFER_MAX_CHARS)
    password: str = Field(default="", max_length=200)
    mode: Literal["replace", "merge"] = "merge"  # al analizar el archivo no se usa
