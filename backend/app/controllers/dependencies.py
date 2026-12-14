"""Dependencias de FastAPI compartidas por los controladores: sesión por cookie y usuario actual."""
from fastapi import Cookie, Depends, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User
from app.services import auth_service

COOKIE = "cuadra_session"


def start_session(response: Response, user: User) -> None:
    response.set_cookie(COOKIE, auth_service.session_token(user), max_age=auth_service.SESSION_HOURS * 3600,
                        httponly=True, samesite="strict", path="/api")


def end_session(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/api")


def current_user(db: Session = Depends(get_db), cuadra_session: str | None = Cookie(default=None)) -> User:
    return auth_service.user_from_token(db, cuadra_session)
