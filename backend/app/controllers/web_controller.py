"""Sirve la web compilada desde la propia API (solo en la app instalada)."""
import pathlib

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


def mount_web(application: FastAPI, directory: str) -> None:
    web = pathlib.Path(directory).resolve()

    @application.get("/{path:path}", include_in_schema=False)
    def web_file(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Not found")
        file = (web / path).resolve()
        if path and file.is_file() and web in file.parents:
            return FileResponse(file)
        return FileResponse(web / "index.html")  # las rutas de la web las resuelve React
