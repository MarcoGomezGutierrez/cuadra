"""Cliente de los metadatos firmados de actualización (The Update Framework, librería python-tuf).

La confianza sale de las firmas, no del canal de descarga. El cliente guarda en `state_dir` lo último que vio
(`data/update/`, que las actualizaciones nunca tocan) y rechaza cualquier versión menor: así un archivo antiguo con
firma válida no puede reenviarse para ocultar una revocación. Todo fallo se convierte en AppError.
"""
import hashlib
import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from tuf.api import exceptions as tuf_errors
from tuf.api.metadata import Metadata
from tuf.api.serialization import DeserializationError
from tuf.ngclient import Updater, UpdaterConfig

from app.exceptions import AppError
from app.integrations.update.layout import LATEST, parse_latest, target_path
from app.utils.i18n import tr
from app.utils.versions import normalize

BUFFER = 1024 * 1024


@dataclass(frozen=True)
class SignedRelease:
    """La última versión según los metadatos firmados y el paquete de este sistema, con su tamaño y SHA-256."""
    version: str
    bundle: str
    length: int
    sha256: str


def _generation(raw: bytes) -> int | None:
    """Línea de claves de una raíz, o None si no se puede leer."""
    try:
        return int(Metadata.from_bytes(raw).signed.unrecognized_fields.get("generation", 1))
    except (ValueError, TypeError, KeyError, AttributeError, DeserializationError):
        return None


def _same_chain(state_dir: Path, embedded_root: bytes) -> bool:
    """False solo si el estado guardado ya tiene una raíz con el mismo número que la de la app y es otra distinta: son
    cadenas de confianza diferentes (por ejemplo, el estado que dejó el canal de pruebas). Una app antigua de la misma
    cadena sí coincide con lo guardado, así que nunca puede devolver la confianza a una clave ya revocada."""
    try:
        shipped = Metadata.from_bytes(embedded_root).signed
        known = state_dir / "root_history" / f"{shipped.version}.root.json"
        return not known.exists() or Metadata.from_bytes(known.read_bytes()).signed.to_dict() == shipped.to_dict()
    except (OSError, ValueError, KeyError, AttributeError, DeserializationError):
        return True


def _bootstrap(state_dir: Path, embedded_root: bytes) -> bytes | None:
    """La raíz inicial, solo si hace falta: la guardada manda, salvo que la de la app sea de una línea de claves más
    nueva (el propietario empezó de cero tras perder la clave raíz y se reinstaló a mano) o de otra cadena de confianza."""
    local = state_dir / "root.json"
    try:
        saved = _generation(local.read_bytes()) if local.exists() else None
    except OSError:
        saved = None
    if saved is None:  # sin estado, o ilegible: se empieza con la raíz de la app
        _reset(state_dir)
        return embedded_root
    shipped = _generation(embedded_root)
    if (shipped is not None and shipped > saved) or not _same_chain(state_dir, embedded_root):
        _reset(state_dir)
        return embedded_root
    return None


def _reset(state_dir: Path) -> None:
    shutil.rmtree(state_dir, ignore_errors=True)
    state_dir.mkdir(parents=True)


def _fail(exc: Exception) -> AppError:
    if isinstance(exc, tuf_errors.ExpiredMetadataError):
        return AppError(502, tr("Los metadatos de actualización han caducado; no se puede comprobar si hay versiones nuevas.",
                                "The update metadata has expired; new versions cannot be checked."), "update_expired")
    if isinstance(exc, tuf_errors.RepositoryError):
        return AppError(502, tr("Los metadatos de actualización no se pueden verificar; no se instala nada.",
                                "The update metadata cannot be verified; nothing is installed."), "update_unverified")
    return AppError(502, tr("No se ha podido consultar las actualizaciones.", "Updates could not be checked."), "update_unreachable")


def find_release(metadata_url: str, targets_url: str, state_dir: Path, embedded_root: bytes, bundle: str | None,
                 allow_prerelease: bool = False) -> SignedRelease | None:
    """Actualiza los metadatos y devuelve la última versión firmada, o None si no hay ninguna o no hay paquete para
    este sistema. Decidir si es más nueva que la instalada le toca al servicio."""
    if bundle is None:
        return None
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    try:
        updater = Updater(str(state_dir), metadata_url, str(state_dir / "targets"), targets_url,
                          config=UpdaterConfig(app_user_agent="cuadra-updater"), bootstrap=_bootstrap(state_dir, embedded_root))
        updater.refresh()
        latest = updater.get_targetinfo(LATEST)
        if latest is None:
            return None
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(updater.download_target(latest, str(Path(tmp) / LATEST))).read_bytes()
        version = parse_latest(raw, allow_prerelease)
        info = updater.get_targetinfo(target_path(version, bundle))
    except (tuf_errors.RepositoryError, tuf_errors.DownloadError, tuf_errors.StorageError, OSError) as exc:
        raise _fail(exc) from exc
    except (ValueError, json.JSONDecodeError) as exc:
        raise _fail(tuf_errors.RepositoryError(str(exc))) from exc
    if info is None:
        return None
    return SignedRelease(version=normalize(version), bundle=bundle, length=info.length, sha256=info.hashes["sha256"])


def verify_bundle(release: SignedRelease, path: Path) -> None:
    """Comprueba el tamaño y el SHA-256 del paquete descargado contra los metadatos firmados. Debe hacerse antes de abrirlo."""
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as handle:
        while chunk := handle.read(BUFFER):
            size += len(chunk)
            digest.update(chunk)
    if size != release.length or digest.hexdigest() != release.sha256:
        raise AppError(502, tr("El paquete descargado no coincide con el firmado; no se instala.",
                               "The downloaded package does not match the signed one; it is not installed."), "update_bundle_mismatch")
