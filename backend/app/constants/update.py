"""Dónde vive lo que identifica esta instalación para las actualizaciones. Todo sale de archivos del paquete: nada de
esto se puede cambiar desde la web ni desde un ajuste."""
import re
from dataclasses import dataclass
from pathlib import Path

# El paquete es: <app>/backend/app/constants/update.py -> <app>/ (VERSION, REPO y CHANNEL los escribe packaging/build.sh)
APP_ROOT = Path(__file__).resolve().parents[3]
CONSTANTS = Path(__file__).resolve().parent
REPO_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
NOTES_MAX_CHARS = 20_000
CHECK_TIMEOUT_SECONDS = 5


@dataclass(frozen=True)
class UpdateChannel:
    branch: str       # rama de la que salen los metadatos firmados
    root_file: str    # primera raíz de confianza, dentro de la app (pública)
    prereleases: bool


# prod: los usuarios. test: solo los paquetes de una versión con sufijo (v2.2.0-rc1), con otras claves y otra rama.
CHANNELS = {
    "prod": UpdateChannel("update-metadata", "update_root.json", False),
    "test": UpdateChannel("update-metadata-test", "update_root_test.json", True),
}
