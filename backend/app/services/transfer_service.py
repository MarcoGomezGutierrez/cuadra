"""Exportar la configuración y los datos a un archivo y traerlos a otro equipo (reemplazando o fusionando)."""
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import backup, migrations
from app.exceptions import AppError
from app.repository import transfer_repository as transfer
from app.schemas.transfer import ExportIn, ImportIn
from app.services import transfer_engine as engine
from app.services import transfer_format as fmt
from app.services import update_service
from app.utils import dates
from app.utils.i18n import tr


def export_file(db: Session, body: ExportIn) -> dict:
    return fmt.build(transfer.dump(db), migrations.latest(), update_service.installed_version() or "development",
                     dates.now().isoformat(timespec="seconds"), body.password)


def _read(body: ImportIn) -> tuple[dict, dict[str, list[dict]]]:
    """El archivo comprobado y sus tablas con los secretos ya devueltos a sus ajustes."""
    data = fmt.parse(body.content, migrations.latest())
    tables = {name: rows for name, rows in data["tables"].items() if name in transfer.NAMES}
    secrets = fmt.open_secrets(data, body.password)
    if "settings" in tables:
        tables["settings"] = fmt.restore_secrets(tables["settings"], secrets)
    return data, tables


def _plan(tables: dict[str, list[dict]], current: dict[str, list[dict]], copy_log: bool) -> engine.Plan:
    try:
        return engine.plan(tables, current, copy_log)
    except (KeyError, TypeError) as exc:
        raise AppError(422, tr("El archivo está incompleto o dañado.", "The file is incomplete or damaged.")) from exc


def inspect(db: Session, body: ImportIn) -> dict:
    """Qué trae el archivo y qué pasaría con cada tabla, sin tocar nada."""
    data, tables = _read(body)
    merged = _plan(tables, transfer.dump(db), copy_log=False)
    now = transfer.counts(db)
    return {
        "exported_at": data.get("exported_at", ""), "app_version": data.get("app_version", ""),
        "has_secrets": bool(data.get("secrets")), "secrets_opened": bool(data.get("secrets")) and bool(body.password),
        "tables": {name: {"file": len(tables.get(name, [])), "current": now[name], "added": len(merged.rows[name]), "skipped": merged.skipped[name]}
                   for name in engine.HANDLED},
    }


def run_import(db: Session, body: ImportIn) -> dict:
    _, tables = _read(body)
    replace = body.mode == "replace"
    current = {} if replace else transfer.dump(db)
    plan = _plan(tables, current, copy_log=replace)
    saved = ""
    try:
        if replace:
            try:
                saved = backup.make().name
            except SystemExit as exc:
                raise AppError(500, tr("No se ha podido hacer la copia de seguridad previa; no se cambia nada.", "The backup could not be made first; nothing was changed.")) from exc
            transfer.wipe(db)
        for name in transfer.NAMES:
            if name in plan.rows:
                transfer.insert_rows(db, name, plan.rows[name])
        db.commit()
    except (SQLAlchemyError, ValueError, TypeError, KeyError) as exc:
        db.rollback()
        raise AppError(422, tr("El archivo no es compatible con esta versión; no se ha cambiado nada.", "The file is not compatible with this version; nothing was changed.")) from exc
    except AppError:
        db.rollback()
        raise
    return {"mode": body.mode, "backup": saved, "added": {name: len(rows) for name, rows in plan.rows.items()}, "skipped": plan.skipped}
