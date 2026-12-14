"""Cifrado de los secretos guardados (token de Jira, enlace del calendario) con la clave de la aplicación."""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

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
