"""Formato de lo que se publica en los metadatos firmados: latest.json y la ruta de cada paquete.

Lo usan el cliente de la app y la herramienta que publica (scripts/update), para que ambos lados no puedan diferir.
"""
import json

from app.utils.versions import is_prerelease, normalize

LATEST = "latest.json"


def target_path(version: str, bundle: str) -> str:
    """Ruta del paquete dentro de los metadatos: <versión>/<archivo>."""
    return f"{normalize(version)}/{bundle}"


def latest_content(version: str) -> bytes:
    """Contenido de latest.json."""
    return json.dumps({"version": normalize(version)}).encode()


def parse_latest(raw: bytes, allow_prerelease: bool = False) -> str:
    """Lee latest.json y devuelve la versión. Lanza ValueError si no es válido o, en producción, si es una prerelease."""
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("version"), str):
        raise ValueError("latest.json has no version")
    version = normalize(data["version"])
    if is_prerelease(version) and not allow_prerelease:
        raise ValueError("a prerelease cannot be the latest version")
    return version
