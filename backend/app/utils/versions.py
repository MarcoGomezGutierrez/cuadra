"""Versiones de la app (2.2.0, 2.2.0-rc1): orden, normalización y detección de compilaciones de desarrollo."""
import re

VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z][0-9A-Za-z.-]*))?$")


def _natural(identifier: str) -> list[tuple[int, int | str]]:
    """rc2 < rc10: los números se comparan como números y el texto como texto."""
    return [(0, int(t)) if t.isdigit() else (1, t) for t in re.findall(r"\d+|\D+", identifier)]


def version_key(version: str) -> tuple:
    """Clave de ordenación: 2.2.0-rc1 < 2.2.0-rc2 < 2.2.0 < 2.10.0. Lanza ValueError si no es una versión."""
    match = VERSION_RE.match(version.strip())
    if not match:
        raise ValueError(f"not a version: {version!r}")
    major, minor, patch, pre = match.groups()
    numbers = (int(major), int(minor), int(patch))
    if pre is None:
        return (*numbers, 1, ())
    return (*numbers, 0, tuple(tuple(_natural(part)) for part in pre.split(".")))


def normalize(version: str) -> str:
    """Quita la v inicial: v2.2.0 -> 2.2.0."""
    version_key(version)
    return version.strip().removeprefix("v")


def is_prerelease(version: str) -> bool:
    return version_key(version)[3] == 0


def is_newer(candidate: str, installed: str) -> bool:
    """Solo una versión estrictamente mayor se ofrece: nunca la misma ni una anterior (sin retrocesos)."""
    return version_key(candidate) > version_key(installed)


def is_development(version: str | None) -> bool:
    """Una compilación de desarrollo no tiene un VERSION válido: no comprueba ni instala nada."""
    if not version:
        return True
    try:
        version_key(version)
    except ValueError:
        return True
    return False
