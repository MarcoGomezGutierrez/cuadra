from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.controllers.dependencies import (
    COOKIE,
    current_user,
    end_session,
    start_session,
)
from app.database.session import get_db
from app.exceptions import AppError
from app.models import User
from app.schemas.auth import PasswordChange, PasswordIn
from app.services import auth_service

public = APIRouter(prefix="/api/auth")
private = APIRouter(prefix="/api/auth", dependencies=[Depends(current_user)])


@public.get("/state")
def state(request: Request, db: Session = Depends(get_db)):
    try:
        auth_service.user_from_token(db, request.cookies.get(COOKIE))
        logged_in = True
    except AppError:
        logged_in = False
    return {"configured": auth_service.is_configured(db), "logged_in": logged_in}


@public.post("/setup")
def setup(body: PasswordIn, response: Response, db: Session = Depends(get_db)):
    start_session(response, auth_service.setup(db, body.password))
    return {"ok": True}


@public.post("/login")
def login(body: PasswordIn, response: Response, db: Session = Depends(get_db)):
    start_session(response, auth_service.login(db, body.password))
    return {"ok": True}


@public.post("/logout")
def logout(response: Response):
    end_session(response)
    return {"ok": True}


@private.post("/password")
def change_password(body: PasswordChange, response: Response, db: Session = Depends(get_db),
                    user: User = Depends(current_user)):
    auth_service.change_password(db, user, body.current, body.new)
    start_session(response, user)
    return {"ok": True}
