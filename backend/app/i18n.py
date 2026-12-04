"""Idioma de los mensajes: la web indica el suyo en la cabecera x-lang de cada petición."""
from contextvars import ContextVar

_language: ContextVar[str] = ContextVar("language", default="es")


def use(language: str | None) -> None:
    _language.set("en" if language == "en" else "es")


def tr(es: str, en: str) -> str:
    return en if _language.get() == "en" else es
