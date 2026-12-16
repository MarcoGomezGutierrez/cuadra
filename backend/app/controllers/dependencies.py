"""Dependencias de FastAPI compartidas por los controladores: sesión por cookie y usuario actual."""
from fastapi import Cookie, Depends, Request, Response
from sqlalchemy.orm import Session

from app.constants.validation import ATTENDANCE_MAX_BYTES
from app.database.session import get_db
from app.exceptions import AppError
from app.models import User
from app.services import auth_service
from app.utils.i18n import tr

COOKIE = "cuadra_session"


async def read_limited(request: Request, limit: int) -> bytes:
    """Cuerpo de la petición sin pasar de limit bytes: se rechaza por la cabecera o en cuanto se supera, sin leerlo entero."""
    too_big = AppError(413, tr("El archivo es demasiado grande", "The file is too large"))
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        raise too_big
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise too_big
    return bytes(body)


async def pdf_body(request: Request) -> bytes:
    """Cuerpo de un PDF subido: así la ruta puede ser síncrona y el análisis corre fuera del hilo de eventos."""
    return await read_limited(request, ATTENDANCE_MAX_BYTES)


def start_session(response: Response, user: User) -> None:
    response.set_cookie(COOKIE, auth_service.session_token(user), max_age=auth_service.SESSION_HOURS * 3600,
                        httponly=True, samesite="strict", path="/api")


def end_session(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/api")


def current_user(db: Session = Depends(get_db), cuadra_session: str | None = Cookie(default=None)) -> User:
    return auth_service.user_from_token(db, cuadra_session)
