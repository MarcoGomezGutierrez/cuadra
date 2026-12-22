"""El archivo de exportación: cómo se construye y cómo se lee y se valida. Sin base de datos."""
import json
from copy import deepcopy

from app.exceptions import AppError
from app.utils import crypto
from app.utils.i18n import tr

FORMAT = "cuadra-export"
VERSION = 1

# Ajustes con datos personales: no van en claro. (ajuste, campo, ¿guardado cifrado en esta base?)
SECRETS = (("jira", "token", True), ("calendar", "url", True), ("sesame_check", "clockwork_url", False))


def _name(setting: str, field: str) -> str:
    return f"{setting}.{field}"


def _unreadable() -> AppError:
    return AppError(422, tr("El archivo no es una exportación de Cuadra.", "The file is not a Cuadra export."))


def _blank_secrets(settings: list[dict]) -> tuple[list[dict], dict[str, str]]:
    """Los ajustes sin sus secretos, y los secretos en claro (el token se descifra con la clave de este equipo)."""
    rows, found = deepcopy(settings), {}
    for row in rows:
        for setting, field, encrypted in SECRETS:
            value = row["value"]
            if row["key"] != setting or not value.get(field):
                continue
            try:
                found[_name(setting, field)] = crypto.decrypt(value[field]) if encrypted else value[field]
            except AppError:
                pass  # no se puede descifrar con la clave de este equipo: se queda sin exportar
            value[field] = ""
    return rows, found


def build(tables: dict[str, list[dict]], schema: int, app_version: str, exported_at: str, password: str) -> dict:
    """El contenido del archivo. Con contraseña, los secretos viajan cifrados con ella; sin ella, no viajan."""
    settings, secrets = _blank_secrets(tables["settings"])
    sealed = crypto.seal(json.dumps(secrets), password) if password and secrets else None
    return {"format": FORMAT, "version": VERSION, "schema": schema, "app_version": app_version, "exported_at": exported_at,
            "tables": {**tables, "settings": settings}, "secrets": sealed}


def parse(content: str, latest_schema: int) -> dict:
    """El archivo leído y comprobado. Se rechaza lo que no es de Cuadra o viene de una versión más nueva."""
    try:
        data = json.loads(content)
    except ValueError as exc:
        raise _unreadable() from exc
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("tables"), dict):
        raise _unreadable()
    if not isinstance(data.get("version"), int) or data["version"] > VERSION or not isinstance(data.get("schema"), int) or data["schema"] > latest_schema:
        raise AppError(422, tr("El archivo es de una versión más nueva de Cuadra. Actualiza la aplicación y vuelve a intentarlo.",
                               "The file comes from a newer version of Cuadra. Update the app and try again."))
    for name, rows in data["tables"].items():
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise _unreadable()
    return data


def open_secrets(data: dict, password: str) -> dict[str, str]:
    """Los secretos del archivo, o nada si no los lleva o no se da contraseña. Contraseña mala: error."""
    sealed = data.get("secrets")
    if not sealed or not password:
        return {}
    try:
        secrets = json.loads(crypto.unseal(sealed, password))
    except ValueError as exc:
        raise _unreadable() from exc
    return {key: value for key, value in secrets.items() if isinstance(value, str)} if isinstance(secrets, dict) else {}


def restore_secrets(settings: list[dict], secrets: dict[str, str]) -> list[dict]:
    """Devuelve los secretos a sus ajustes, cifrados con la clave de este equipo los que así se guardan."""
    rows = deepcopy(settings)
    for row in rows:
        for setting, field, encrypted in SECRETS:
            plain = secrets.get(_name(setting, field))
            if row["key"] == setting and plain:
                row["value"][field] = crypto.encrypt(plain) if encrypted else plain
    return rows
