"""Descarga del paquete de una release. Solo https, solo los servidores de GitHub y nunca más bytes de los firmados."""
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.exceptions import AppError
from app.utils.i18n import tr

ALLOWED_HOSTS = ("github.com",)
ALLOWED_SUFFIXES = (".githubusercontent.com",)
MAX_REDIRECTS = 5
TIMEOUT_SECONDS = 60
CHUNK = 256 * 1024


def check_url(url: str) -> str:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if parsed.scheme != "https" or not (host in ALLOWED_HOSTS or host.endswith(ALLOWED_SUFFIXES)):
        raise AppError(502, tr("La descarga no viene de un servidor permitido.", "The download is not from an allowed server."), "update_bad_host")
    return url


def download(url: str, destination: Path, max_bytes: int, on_progress: Callable[[int], None] | None = None) -> None:
    """Descarga a `destination` sin pasar de `max_bytes` (el tamaño firmado) y sigue las redirecciones comprobando cada una.
    `on_progress` recibe los bytes descargados hasta el momento."""
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False, headers={"User-Agent": "cuadra-updater"}) as client:
            for _ in range(MAX_REDIRECTS + 1):
                with client.stream("GET", check_url(url)) as response:
                    if response.is_redirect:
                        url = str(response.next_request.url) if response.next_request else ""
                        continue
                    response.raise_for_status()
                    received = 0
                    with open(destination, "wb") as out:
                        for chunk in response.iter_bytes(CHUNK):
                            received += len(chunk)
                            if received > max_bytes:
                                raise AppError(502, tr("El paquete es mayor de lo firmado.", "The package is larger than the signed size."),
                                               "update_bundle_mismatch")
                            out.write(chunk)
                            if on_progress:
                                on_progress(received)
                    return
    except httpx.HTTPError as exc:
        raise AppError(502, tr("No se ha podido descargar la actualización.", "The update could not be downloaded."), "update_unreachable") from exc
    raise AppError(502, tr("Demasiadas redirecciones al descargar.", "Too many redirects while downloading."), "update_unreachable")
