"""Cifrado de los secretos guardados (token de Jira, enlace del calendario) con la clave de la aplicación."""
import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from app.config.settings import env
from app.exceptions import AppError
from app.utils.i18n import tr


def derive_key(purpose: str) -> bytes:
    """Clave distinta para cada uso, derivada de la clave de la aplicación."""
    return hashlib.sha256(f"{purpose}:{env().app_secret_key}".encode()).digest()


def _fernet() -> Fernet:
    return Fernet(base64.urlsafe_b64encode(derive_key("fernet")))


def encrypt(text: str) -> str:
    return _fernet().encrypt(text.encode()).decode()


def decrypt(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise AppError(400, tr("No se puede descifrar el secreto guardado. Vuelve a introducirlo.", "The stored secret cannot be decrypted. Enter it again.")) from exc


def _password_fernet(password: str, salt: bytes) -> Fernet:
    key = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode())
    return Fernet(base64.urlsafe_b64encode(key))


def seal(text: str, password: str) -> dict[str, str]:
    """Cifra un texto con una contraseña (no con la clave de este equipo), para llevarlo a otro."""
    salt = os.urandom(16)
    return {"salt": base64.b64encode(salt).decode(), "data": _password_fernet(password, salt).encrypt(text.encode()).decode()}


def unseal(sealed: dict[str, str], password: str) -> str:
    try:
        return _password_fernet(password, base64.b64decode(sealed["salt"])).decrypt(sealed["data"].encode()).decode()
    except (InvalidToken, KeyError, ValueError, TypeError) as exc:
        raise AppError(400, tr("La contraseña del archivo no es correcta.", "The file password is not correct.")) from exc
