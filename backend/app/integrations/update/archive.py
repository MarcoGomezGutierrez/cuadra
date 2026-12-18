"""Extracción segura de un paquete descargado (.tar.gz o .zip) en una carpeta nueva.

El paquete ya se comprobó contra los metadatos firmados, así que esto es una segunda barrera: ninguna entrada puede salir
de la carpeta, no se admiten dispositivos ni enlaces duros, un enlace simbólico solo vale si apunta dentro de la carpeta
(el Python autocontenido los lleva), y hay un tope de archivos y de tamaño descomprimido (bombas zip).
"""
import re
import shutil
import stat
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

from app.exceptions import AppError
from app.utils.i18n import tr

MAX_FILES = 50_000
MAX_BYTES = 1_500_000_000
_DRIVE = re.compile(r"^[A-Za-z]:")


def _unsafe(reason: str) -> AppError:
    return AppError(422, tr(f"El paquete no es seguro ({reason}); no se instala.", f"The package is not safe ({reason}); it is not installed."),
                    "update_unsafe_archive")


def _check_name(name: str) -> None:
    if not name or name.startswith(("/", "\\")) or "\\" in name or _DRIVE.match(name) or ".." in PurePosixPath(name).parts or "\x00" in name:
        raise _unsafe("a path leaves the folder")


def _check_totals(count: int, size: int) -> None:
    if count > MAX_FILES or size > MAX_BYTES:
        raise _unsafe("too many or too large files")


def _inside(target: Path, root: Path) -> bool:
    try:
        target.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _extract_tar(archive: Path, target: Path) -> None:
    with tarfile.open(archive, "r:gz") as tar:
        count = size = 0
        members = tar.getmembers()
        for member in members:
            _check_name(member.name.removeprefix("./") or "x")
            if member.isdev() or member.islnk() or member.isfifo():
                raise _unsafe("a device, pipe or hard link")
            count += 1
            size += max(member.size, 0)
            _check_totals(count, size)
        try:
            tar.extractall(target, members=members, filter="data")  # el filtro "data" rechaza rutas y enlaces que salen de la carpeta
        except (tarfile.TarError, OSError) as exc:
            raise _unsafe("it could not be extracted safely") from exc


def _extract_zip(archive: Path, target: Path) -> None:
    with zipfile.ZipFile(archive) as bundle:
        infos = bundle.infolist()
        _check_totals(len(infos), sum(i.file_size for i in infos))
        for info in infos:
            _check_name(info.filename)
            if stat.S_ISLNK(info.external_attr >> 16):
                raise _unsafe("a link")
            destination = target / info.filename
            if not _inside(destination, target):
                raise _unsafe("a path leaves the folder")
        try:
            bundle.extractall(target)
        except (zipfile.BadZipFile, OSError) as exc:
            raise _unsafe("it could not be extracted safely") from exc


def extract(archive: Path, target: Path) -> None:
    """Extrae en `target`, que no debe existir. Si algo falla, no deja nada a medias."""
    target = Path(target)
    if target.exists():
        raise _unsafe("the destination already exists")
    target.mkdir(parents=True)
    try:
        if str(archive).endswith(".zip"):
            _extract_zip(Path(archive), target)
        else:
            _extract_tar(Path(archive), target)
    except (tarfile.TarError, zipfile.BadZipFile, EOFError, OSError) as exc:
        shutil.rmtree(target, ignore_errors=True)
        raise _unsafe("the archive is damaged") from exc
    except AppError:
        shutil.rmtree(target, ignore_errors=True)
        raise
