"""Decisiones puras de la actualización desde la app: qué paquete es de este sistema y qué versión se ofrece.

Sin red, sin base de datos y sin FastAPI (B5): se prueba sola. Los datos que llegan aquí ya vienen verificados por los
metadatos firmados; aun así se validan de nuevo y un dato raro se rechaza con ValueError.
"""
from app.utils.versions import is_development, is_newer, normalize

# (sistema, arquitectura) -> sufijo del paquete publicado en cada release (cuadra-<sufijo>)
_BUNDLES = {
    ("windows", "amd64"): "windows-x64.zip",
    ("windows", "x86_64"): "windows-x64.zip",
    ("darwin", "arm64"): "macos-arm64.tar.gz",
    ("linux", "x86_64"): "linux-x64.tar.gz",
    ("linux", "amd64"): "linux-x64.tar.gz",
}


def bundle_file(system: str, machine: str) -> str | None:
    """Nombre del paquete de este sistema (cuadra-linux-x64.tar.gz...) o None si no hay paquete para él."""
    suffix = _BUNDLES.get((system.lower(), machine.lower()))
    return f"cuadra-{suffix}" if suffix else None


def offer(installed: str | None, latest: str | None) -> str | None:
    """La versión que hay para instalar, o None: nunca en una compilación de desarrollo ni una igual o anterior a la instalada."""
    if is_development(installed) or not latest or not is_newer(latest, installed):
        return None
    return normalize(latest)


def muted(offered: str, dismissed: str, manual: bool) -> bool:
    """Si el aviso de esta versión se calla: el usuario la descartó y la comprobación es la automática.

    La versión sigue existiendo (el indicador del menú se queda hasta que se instale); solo se calla la ventana que pregunta.
    La comprobación manual no calla nada, y una versión más nueva que la descartada vuelve a preguntar.
    """
    return not manual and bool(dismissed) and normalize(offered) == normalize(dismissed)
