from fastapi import APIRouter

from app.database import migrations
from app.services import update_service

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"ok": True, "schema": migrations.latest(), "version": update_service.installed_version()}  # el lanzador y el actualizador lo usan
