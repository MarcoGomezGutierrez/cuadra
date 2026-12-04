import base64
import hashlib
import time
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from .config import env
from .db import get_db
from .i18n import tr
from .models import User

COOKIE = "cuadra_session"
SESSION_HOURS = 24 * 14
hasher = PasswordHasher()
_failures: list[float] = []


def hash_password(password: str) -> str:
    return hasher.hash(password)


def check_password(password: str, hashed: str) -> bool:
    now = time.monotonic()
    _failures[:] = [t for t in _failures if now - t < 300]
    if len(_failures) >= 8:
        raise HTTPException(429, tr("Demasiados intentos. Espera unos minutos.", "Too many attempts. Wait a few minutes."))
    try:
        hasher.verify(hashed, password)
        _failures.clear()
        return True
    except Argon2Error:
        _failures.append(now)
        return False


def _key(purpose: str) -> bytes:
    return hashlib.sha256(f"{purpose}:{env().app_secret_key}".encode()).digest()


def encrypt(text: str) -> str:
    return Fernet(base64.urlsafe_b64encode(_key("fernet"))).encrypt(text.encode()).decode()


def decrypt(token: str) -> str:
    try:
        return Fernet(base64.urlsafe_b64encode(_key("fernet"))).decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise HTTPException(400, tr("No se puede descifrar el secreto guardado. Vuelve a introducirlo.", "The stored secret cannot be decrypted. Enter it again.")) from exc


def start_session(response: Response, user: User) -> None:
    payload = {"sub": str(user.id), "v": user.session_version, "exp": datetime.now(UTC) + timedelta(hours=SESSION_HOURS)}
    token = jwt.encode(payload, _key("jwt"), algorithm="HS256")
    response.set_cookie(COOKIE, token, max_age=SESSION_HOURS * 3600, httponly=True, samesite="strict", path="/api")


def current_user(db: Session = Depends(get_db), cuadra_session: str | None = Cookie(default=None)) -> User:
    if cuadra_session:
        try:
            data = jwt.decode(cuadra_session, _key("jwt"), algorithms=["HS256"])
            user = db.get(User, int(data["sub"]))
            if user and user.session_version == data["v"]:
                return user
        except jwt.PyJWTError:
            pass
    raise HTTPException(401, tr("Sesión no válida", "Invalid session"))
