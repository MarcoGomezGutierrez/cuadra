"""Lectura y escritura de todas las tablas de datos (menos los usuarios) para exportar e importar."""
from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Time, delete, func, insert, select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registra todas las tablas en Base.metadata antes de listarlas)
from app.database.base import Base

EXCLUDED = ("users",)  # la contraseña de acceso no viaja: se crea en cada equipo
TABLES = [t for t in Base.metadata.sorted_tables if t.name not in EXCLUDED]
NAMES = [t.name for t in TABLES]
_BY_NAME = {t.name: t for t in TABLES}


def _plain(value):
    return value.isoformat() if isinstance(value, (date, datetime, time)) else value


def _typed(column, value):
    if value is None:
        return None
    if isinstance(column.type, DateTime):
        return datetime.fromisoformat(value)
    if isinstance(column.type, Date):
        return date.fromisoformat(value)
    if isinstance(column.type, Time):
        return time.fromisoformat(value)
    return value


def dump(db: Session) -> dict[str, list[dict]]:
    """Todas las filas, ya como valores de JSON (las fechas en ISO)."""
    return {t.name: [{key: _plain(value) for key, value in row.items()} for row in db.execute(select(t)).mappings()] for t in TABLES}


def counts(db: Session) -> dict[str, int]:
    return {t.name: db.scalar(select(func.count()).select_from(t)) or 0 for t in TABLES}


def wipe(db: Session) -> None:
    """Vacía las tablas de datos, las que dependen de otras primero."""
    for table in reversed(TABLES):
        db.execute(delete(table))


def insert_rows(db: Session, name: str, rows: list[dict]) -> None:
    """Inserta filas con valores de JSON. Las columnas que el archivo no trae toman su valor por defecto."""
    table = _BY_NAME[name]
    prepared = [{c.name: _typed(c, row[c.name]) for c in table.columns if c.name in row} for row in rows]
    if prepared:
        db.execute(insert(table), prepared)
