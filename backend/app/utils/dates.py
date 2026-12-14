"""Fechas de la aplicación. Se llama siempre como `dates.today()` para poder sustituirla en las pruebas."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.config.settings import env


def today() -> date:
    return datetime.now(ZoneInfo(env().timezone)).date()
