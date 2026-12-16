"""Punto de entrada: crea la aplicación y conecta las piezas. Aquí no hay rutas, esquemas ni consultas."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.config.settings import env
from app.controllers import routers
from app.controllers.web_controller import mount_web
from app.database import migrations
from app.database.session import engine
from app.exceptions import AppError
from app.middleware.request_guard import require_app_header


@asynccontextmanager
async def lifespan(_: FastAPI):
    migrations.prepare(engine)
    yield


app = FastAPI(title="Cuadra", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=env().allowed_hosts.split(","))
app.middleware("http")(require_app_header)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return JSONResponse({"detail": exc.message, **({"code": exc.code} if exc.code else {})}, status_code=exc.status_code)


for router in routers:
    app.include_router(router)

# En la app instalada la sirve esta misma aplicación; en desarrollo la sirve Vite y WEB_DIR queda vacío.
# Va la última: es la ruta comodín.
if env().web_dir:
    mount_web(app, env().web_dir)
