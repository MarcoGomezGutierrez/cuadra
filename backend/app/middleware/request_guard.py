"""Idioma de la petición, protección CSRF por cabecera y cabeceras de seguridad de cada respuesta."""
from fastapi import Request
from fastapi.responses import JSONResponse

from app.utils import i18n
from app.utils.i18n import tr

CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"


async def require_app_header(request: Request, call_next):
    i18n.use(request.headers.get("x-lang"))
    # Un formulario de otra web no puede añadir esta cabecera: protege frente a CSRF.
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-cuadra") != "1":
        return JSONResponse({"detail": tr("Petición no permitida", "Request not allowed")}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response
