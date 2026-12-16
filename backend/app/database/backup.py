"""Copia de seguridad manual de la base de datos: python -m app.database.backup"""
import sqlite3
from datetime import datetime
from pathlib import Path

from app.config.settings import env


def make() -> Path:
    source_path = Path(env().data_dir) / "cuadra.db"
    if not source_path.exists():
        raise SystemExit(f"No hay base de datos en {source_path}")
    folder = source_path.parent / "backups"
    folder.mkdir(exist_ok=True)
    target = folder / f"cuadra-manual-{datetime.now():%Y%m%d-%H%M%S}.db"
    source, copy = sqlite3.connect(source_path), sqlite3.connect(target)
    with copy:
        source.backup(copy)  # coherente aunque la aplicación esté en marcha
    copy.close()
    source.close()
    return target


if __name__ == "__main__":
    print(f"Copia guardada en {make()}")
