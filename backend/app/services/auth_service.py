"""Contraseña única, sesiones y límite de intentos. Sin FastAPI: la cookie la pone el controlador."""
import time
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from sqlalchemy.orm import Session

from app.exceptions import AppError
from app.models import User
from app.repository import user_repository
from app.utils.crypto import derive_key
from app.utils.i18n import tr

SESSION_HOURS = 24 * 14
hasher = PasswordHasher()
_failures: list[float] = []


def hash_password(password: str) -> str:
    return hasher.hash(password)


def check_password(password: str, hashed: str) -> bool:
    now = time.monotonic()
    _failures[:] = [t for t in _failures if now - t < 300]
    if len(_failures) >= 8:
        raise AppError(429, tr("Demasiados intentos. Espera unos minutos.", "Too many attempts. Wait a few minutes."))
    try:
        hasher.verify(hashed, password)
        _failures.clear()
        return True
    except Argon2Error:
        _failures.append(now)
        return False


def session_token(user: User) -> str:
    payload = {"sub": str(user.id), "v": user.session_version, "exp": datetime.now(UTC) + timedelta(hours=SESSION_HOURS)}
    return jwt.encode(payload, derive_key("jwt"), algorithm="HS256")


def user_from_token(db: Session, token: str | None) -> User:
    if token:
        try:
            data = jwt.decode(token, derive_key("jwt"), algorithms=["HS256"])
            user = user_repository.get(db, int(data["sub"]))
            if user and user.session_version == data["v"]:
                return user
        except jwt.PyJWTError:
            pass
    raise AppError(401, tr("Sesión no válida", "Invalid session"))


def is_configured(db: Session) -> bool:
    return user_repository.first(db) is not None


def setup(db: Session, password: str) -> User:
    if user_repository.first(db):
        raise AppError(409, tr("La aplicación ya tiene contraseña", "The app already has a password"))
    user = user_repository.add(db, User(id=1, password_hash=hash_password(password)))
    db.commit()
    return user


def login(db: Session, password: str) -> User:
    user = user_repository.first(db)
    if not user or not check_password(password, user.password_hash):
        raise AppError(401, tr("Contraseña incorrecta", "Wrong password"))
    return user


def change_password(db: Session, user: User, current: str, new: str) -> None:
    if not check_password(current, user.password_hash):
        raise AppError(400, tr("La contraseña actual no es correcta", "The current password is not correct"))
    user.password_hash = hash_password(new)
    user.session_version += 1
    db.commit()
