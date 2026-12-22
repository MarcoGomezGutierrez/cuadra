"""Sirve la web compilada desde la propia API (solo en la app instalada)."""
import os
import pathlib

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


def _file_inside(root: str, path: str) -> str | None:
    """El archivo de la web que nombra la ruta, o None. Se comprueba que queda dentro de la carpeta antes de tocar el disco."""
    if not path or "\x00" in path:
        return None
    full = os.path.normpath(os.path.join(root, path))
    if not full.startswith(root + os.sep):
        return None
    return full if os.path.isfile(full) else None


def mount_web(application: FastAPI, directory: str) -> None:
    web = pathlib.Path(directory).resolve()
    root = str(web)

    @application.get("/{path:path}", include_in_schema=False)
    def web_file(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Not found")
        file = _file_inside(root, path)
        if file is not None:
            return FileResponse(file)
        return FileResponse(web / "index.html")  # las rutas de la web las resuelve React
