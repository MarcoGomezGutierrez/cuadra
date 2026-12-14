"""Versiones del esquema de la base de datos.

La versión se guarda en la propia base (PRAGMA user_version). La versión 1 es el esquema inicial.
Para cambiar el esquema: añade un paso a MIGRATIONS con la versión siguiente y una función que
aplique el cambio sobre la base anterior. Las tablas nuevas las crea create_all; los pasos solo
tocan lo que ya existía (columnas, índices, datos). Nunca edites un paso ya publicado.
"""
import sqlite3
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from sqlalchemy import Connection, Engine, inspect

from app import models  # noqa: F401  (registra todas las tablas en Base.metadata)
from app.database.base import Base

Step = Callable[[Connection], None]



def _attendance_tables(conn: Connection) -> None:
    """Esquema 2: tablas de fichajes importados. Solo tablas nuevas, las crea create_all al terminar;
    el paso existe para subir la versión y que una aplicación anterior se niegue a abrir estos datos."""


def _telework_tables(conn: Connection) -> None:
    """Esquema 3: etiquetas de fichaje clasificadas por el usuario y fases de objetivo de teletrabajo. Solo tablas
    nuevas, las crea create_all al terminar; el paso sube la versión."""


MIGRATIONS: dict[int, Step] = {2: _attendance_tables, 3: _telework_tables}  # {3: añadir_columna, ...}
KEEP_BACKUPS = 5


def latest() -> int:
    return 1 + len(MIGRATIONS)


class DatabaseTooNew(RuntimeError):
    pass


def _backup(path: Path, version: int) -> Path:
    folder = path.parent / "backups"
    folder.mkdir(exist_ok=True)
    target = folder / f"cuadra-v{version}-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    source = sqlite3.connect(path)
    copy = sqlite3.connect(target)
    with copy:
        source.backup(copy)  # copia coherente aunque la base esté en modo WAL
    copy.close()
    source.close()
    for old in sorted(folder.glob("cuadra-v*.db"), key=lambda p: p.stat().st_mtime_ns)[:-KEEP_BACKUPS]:
        old.unlink()
    return target


def prepare(engine: Engine) -> None:
    """Crea la base si es nueva, o la sube de versión con copia de seguridad previa."""
    if engine.dialect.name != "sqlite":
        Base.metadata.create_all(engine)
        return
    path = Path(engine.url.database)
    with engine.connect() as conn:
        version = conn.exec_driver_sql("PRAGMA user_version").scalar_one()
        has_tables = bool(inspect(conn).get_table_names())
    newest = latest()
    if version > newest:
        raise DatabaseTooNew(
            f"Los datos son de una versión más nueva de Cuadra (esquema {version}; esta aplicación llega al {newest}). "
            "Instala la última versión: los datos no se han modificado.")
    if not has_tables:
        Base.metadata.create_all(engine)
        with engine.begin() as conn:
            conn.exec_driver_sql(f"PRAGMA user_version={newest}")
        return
    version = max(version, 1)  # una base con tablas y sin versión es el esquema inicial
    if version < newest:
        backup = _backup(path, version)
        for target in range(version + 1, newest + 1):
            try:
                with engine.begin() as conn:
                    MIGRATIONS[target](conn)
                    conn.exec_driver_sql(f"PRAGMA user_version={target}")
            except Exception as exc:
                raise RuntimeError(f"Falló la migración al esquema {target}. Tus datos están a salvo en {backup}.") from exc
    Base.metadata.create_all(engine)
