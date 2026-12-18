"""Arranque del actualizador: un script de la versión instalada, ya de confianza, que corre separado de la app.

No puede ejecutarse desde `app/`, que es justo lo que va a sustituir, así que se copia antes a una carpeta privada. Se
lanza desacoplado (sobrevive a que la app se pare) y con los argumentos como lista, sin shell.
"""
import os
import shutil
import subprocess
from pathlib import Path

from app.exceptions import AppError
from app.utils.i18n import tr
from app.utils.versions import normalize

WINDOWS = os.name == "nt"
SCRIPT = "update.ps1" if WINDOWS else "update.sh"


def start(app_root: Path, version: str, port: str, work: Path) -> None:
    """Copia el actualizador instalado a `work` y lo lanza desacoplado. Los archivos nuevos ya están en <instalación>/app.new."""
    source = Path(app_root) / "scripts" / SCRIPT
    if not source.is_file() or not port.isdigit():
        raise AppError(409, tr("Esta instalación no puede actualizarse sola.", "This installation cannot update itself."), "update_no_updater")
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, mode=0o700)
    private = work / SCRIPT
    shutil.copy2(source, private)
    install = str(Path(app_root).parent)
    # Fuera de app/: el servidor corre con su carpeta de trabajo dentro de ella y el actualizador la heredaría, y Windows no deja
    # renombrar una carpeta en la que un proceso tiene su carpeta de trabajo.
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True, "cwd": install}
    if WINDOWS:
        # Sin DETACHED_PROCESS: PowerShell se cierra al instante si no tiene consola. Sin ventana y en otro grupo basta.
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(private),
                          "-Dir", install, "-Version", normalize(version), "-Port", port], creationflags=flags, **quiet)
    else:
        subprocess.Popen(["bash", str(private), install, normalize(version), port], start_new_session=True, **quiet)
