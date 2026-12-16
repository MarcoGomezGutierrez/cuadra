from fastapi import APIRouter

from app.database import migrations

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"ok": True, "schema": migrations.latest()}  # el lanzador lo usa para reconocer esta versión
