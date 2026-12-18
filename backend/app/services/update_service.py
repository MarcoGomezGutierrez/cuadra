"""Actualización desde la app: comprobar si hay una versión nueva firmada y recordar qué no quiere ver el usuario.

La confianza sale de los metadatos firmados (integrations/update). Lo que dicen las notas de GitHub solo se muestra.
"""
import os
import shutil
import threading
from pathlib import Path
from platform import machine, system

from sqlalchemy.orm import Session

from app.config.settings import env
from app.constants import update as paths
from app.exceptions import AppError
from app.integrations.github import releases
from app.integrations.update import archive, download, tuf_client, updater
from app.repository import setting_repository as settings
from app.services import update_engine, update_progress
from app.utils import dates
from app.utils.i18n import tr
from app.utils.versions import is_development, normalize

_cache: dict = {}  # última comprobación de esta sesión: recargar la página no repite la petición
_installing = threading.Lock()
SPACE_FACTOR = 4  # descarga + archivos extraídos + margen


def _read(name: str) -> str:
    try:
        return (paths.APP_ROOT / name).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def installed_version() -> str | None:
    """La versión instalada, o None en una compilación de desarrollo (sin VERSION válido)."""
    version = _read("VERSION")
    return None if is_development(version) else normalize(version)


def channel_name() -> str:
    return "test" if _read("CHANNEL") == "test" else "prod"


def _configuration() -> tuple[str, paths.UpdateChannel, bytes] | None:
    """(repositorio, canal, raíz de confianza) o None si esta instalación no puede comprobar actualizaciones."""
    repo = _read("REPO")
    channel = paths.CHANNELS[channel_name()]
    root_file = paths.CONSTANTS / channel.root_file
    if not paths.REPO_PATTERN.match(repo) or not root_file.is_file():
        return None
    return repo, channel, root_file.read_bytes()


def _urls(repo: str, channel: paths.UpdateChannel) -> tuple[str, str]:
    base = f"https://raw.githubusercontent.com/{repo}/{channel.branch}"
    return base, f"{base}/targets"


def settings_view(db: Session) -> dict:
    value = settings.read(db, "updates")
    return {"check_on_start": value["check_on_start"], "dismissed_version": value["dismissed_version"]}


def last_result(installed: str | None = None) -> dict | None:
    """El resultado del último intento de actualizar, que el actualizador deja como última línea RESULT de data/update.log.

    Un fallo deja de contar cuando la versión que falló ya está instalada (o hay una posterior), aunque sea por otra vía."""
    try:
        lines = (Path(env().data_dir) / "update.log").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        if " RESULT " in line:
            _, _, rest = line.partition(" RESULT ")
            outcome, _, detail = rest.partition(" ")
            if outcome != "ok" and installed and _already_installed(detail, installed):
                return None
            return {"ok": outcome == "ok", "detail": detail.strip()}
    return None


def _already_installed(detail: str, installed: str) -> bool:
    """El detalle de un fallo empieza por la versión que se intentaba instalar."""
    try:
        return not update_engine.is_newer(detail.split()[0], installed)
    except (ValueError, IndexError):
        return False


def status(db: Session) -> dict:
    version = installed_version()
    return {"installed": version, "development": version is None, "configured": _configuration() is not None,
            "channel": channel_name(), "last_result": last_result(version), **settings_view(db)}


def save(db: Session, check_on_start: bool) -> dict:
    settings.write(db, "updates", {"check_on_start": check_on_start})
    db.commit()
    return settings_view(db)


def dismiss(db: Session, version: str) -> dict:
    """"No actualizar y no recordármelo": la comprobación automática no vuelve a ofrecer esta versión."""
    try:
        clean = normalize(version)
    except ValueError as exc:
        raise AppError(422, tr("Versión no válida", "Invalid version")) from exc
    settings.write(db, "updates", {"dismissed_version": clean})
    db.commit()
    return settings_view(db)


def check(db: Session, manual: bool = False, refresh: bool = False) -> dict:
    """Busca una versión nueva. La automática es silenciosa si algo falla y respeta los ajustes; la manual siempre
    pregunta, ofrece también la versión descartada y explica el fallo.

    La respuesta se guarda mientras corre el servidor para no repetir la petición al recargar la pantalla. `refresh` (la primera
    comprobación al abrir la aplicación) y la manual no se fían de ella y vuelven a preguntar."""
    installed = installed_version()
    options = settings.read(db, "updates")
    base = {"installed": installed, "channel": channel_name(), "version": None, "notes": "", "checked_at": None}
    if installed is None:
        return {**base, "state": "development"}
    if not manual and not options["check_on_start"]:
        return {**base, "state": "disabled"}
    configuration = _configuration()
    if configuration is None:
        return {**base, "state": "unavailable", "code": "update_not_configured"}
    repo, channel, root = configuration
    try:
        release = _release(repo, channel, root, force=manual or refresh)
    except AppError as error:
        if manual:
            raise
        return {**base, "state": "unavailable", "code": error.code}
    offered = update_engine.offer(installed, release.version if release else None)
    result = {**base, "state": "available" if offered else "up_to_date", "version": offered, "muted": False,
              "checked_at": dates.now().isoformat()}
    if offered:
        result["muted"] = update_engine.muted(offered, options["dismissed_version"], manual)
        if not result["muted"]:
            result["notes"] = releases.notes(repo, offered)
    return result


def _release(repo: str, channel: paths.UpdateChannel, root: bytes, force: bool):
    if not force and "release" in _cache:
        return _cache["release"]
    metadata, targets = _urls(repo, channel)
    state_dir = Path(env().data_dir) / "update"
    release = tuf_client.find_release(metadata, targets, state_dir, root, update_engine.bundle_file(system(), machine()),
                                      allow_prerelease=channel.prereleases)
    _cache["release"] = release
    return release


def forget() -> None:
    """Olvida la comprobación guardada (la usan las pruebas y la instalación al terminar)."""
    _cache.clear()


def _refuse(status_code: int, es: str, en: str, code: str) -> AppError:
    return AppError(status_code, tr(es, en), code)


def install(db: Session) -> dict:
    """Descarga la versión firmada, la comprueba, la extrae junto a app/ y lanza el actualizador, que hace el cambio.

    No recibe dirección ni versión: instala lo que dicen los metadatos firmados. Cualquier fallo antes de lanzar el
    actualizador deja la instalación como estaba.
    """
    installed = installed_version()
    configuration = _configuration()
    if installed is None or configuration is None or paths.APP_ROOT.name != "app":
        raise _refuse(409, "Esta instalación no puede actualizarse sola.", "This installation cannot update itself.", "update_not_installed")
    if not _installing.acquire(blocking=False):
        raise _refuse(409, "Ya hay una actualización en curso.", "An update is already in progress.", "update_in_progress")
    try:
        repo, channel, root = configuration
        release = _release(repo, channel, root, force=True)
        offered = update_engine.offer(installed, release.version if release else None)
        if release is None or offered is None:
            raise _refuse(409, "No hay una versión nueva.", "There is no newer version.", "update_none")
        _stage(repo, release, offered)
        forget()
        return {"state": "installing", "version": offered}
    finally:
        _installing.release()


def progress() -> dict:
    """En qué punto va la instalación: la pantalla de actualización lo consulta mientras `install` descarga y prepara."""
    return update_progress.snapshot()


def _stage(repo: str, release: tuf_client.SignedRelease, version: str) -> None:
    install_dir = paths.APP_ROOT.parent
    work = Path(env().data_dir) / "update"
    if shutil.disk_usage(install_dir).free < release.length * SPACE_FACTOR:
        raise _refuse(507, "No hay espacio suficiente para actualizar.", "There is not enough free space to update.", "update_no_space")
    (work / "download").mkdir(parents=True, exist_ok=True)
    package = work / "download" / release.bundle
    new_dir = install_dir / "app.new"
    shutil.rmtree(new_dir, ignore_errors=True)
    update_progress.begin(release.length)
    try:
        download.download(f"https://github.com/{repo}/releases/download/v{version}/{release.bundle}", package, release.length,
                          update_progress.received)
        update_progress.phase("verifying")
        tuf_client.verify_bundle(release, package)
        update_progress.phase("preparing")
        archive.extract(package, new_dir)
        _check_extracted(new_dir, version)
        update_progress.phase("launching")
        updater.start(paths.APP_ROOT, version, os.environ.get("CUADRA_PORT", "8737"), work / "run")
    except BaseException:
        update_progress.reset()
        shutil.rmtree(new_dir, ignore_errors=True)
        raise
    finally:
        package.unlink(missing_ok=True)


def _check_extracted(new_dir: Path, version: str) -> None:
    """Lo extraído debe ser de verdad esta versión de Cuadra: el código y el VERSION que dicen lo firmado."""
    try:
        stamped = (new_dir / "VERSION").read_text(encoding="utf-8").strip()
        same = normalize(stamped) == version and (new_dir / "backend" / "app" / "main.py").is_file()
    except (OSError, ValueError):
        same = False
    if not same:
        raise _refuse(422, "El paquete no es la versión anunciada; no se instala.", "The package is not the announced version; it is not installed.", "update_wrong_package")
