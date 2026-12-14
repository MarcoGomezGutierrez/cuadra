"""Estructura común que devuelve cualquier importador de fichajes y la interfaz que implementan.

Un importador nuevo (otra aplicación de control horario) solo tiene que devolver un ParsedMonth: el resto
de la aplicación no sabe de qué proveedor viene. Los modos y los tipos de día son los mismos para todos.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Protocol

MODES = ("onsite", "web", "other")
DAY_KINDS = ("none", "holiday", "vacation", "company_day")


@dataclass
class ParsedSegment:
    label: str                    # tipo de fichaje tal como lo escribe el proveedor ("" si no lo tiene)
    start: time | None
    end: time | None
    minutes: int
    mode: str                     # onsite | web | other


@dataclass
class ParsedDay:
    day: date
    kind: str                     # none | holiday | vacation | company_day
    worked: int = 0               # minutos
    theoretical: int = 0
    first_in: time | None = None
    last_out: time | None = None
    mode: str | None = None
    open: bool = False            # entrada sin salida: el proveedor cuenta su tiempo teórico como falta
    segments: list[ParsedSegment] = field(default_factory=list)


@dataclass
class ParsedMonth:
    provider: str
    month: str                    # AAAA-MM
    period_start: date
    period_end: date
    generated_at: datetime | None
    theoretical: int
    worked: int
    balance: int
    accumulated: int              # saldo acumulado del año según el proveedor
    accumulated_since: date | None
    days: list[ParsedDay]


class Importer(Protocol):
    provider: str                 # identificador que se guarda en la base de datos
    name: str                     # nombre para mostrar

    def detect(self, data: bytes) -> bool:
        """¿Parece un documento de este proveedor?"""

    def parse(self, data: bytes, year: int | None = None) -> ParsedMonth:
        """Lee un documento; lanza AppError(422) si no es válido o si su formato ha cambiado.

        year solo se usa si el documento no dice en ningún sitio de qué año es; si tampoco se da, el error
        lleva el código year_required para que la aplicación se lo pregunte al usuario."""
