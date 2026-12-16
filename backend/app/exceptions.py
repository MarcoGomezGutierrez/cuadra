"""Errores de dominio. Los servicios y las integraciones los lanzan; solo main.py los traduce a HTTP."""


class AppError(Exception):
    """Error esperado con el código HTTP que le corresponde y un mensaje ya traducido (tr)."""

    def __init__(self, status_code: int, message: str, code: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.code = code  # identificador estable para que la web actúe sin leer el texto (p. ej. year_required)
