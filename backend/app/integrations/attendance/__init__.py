"""Importadores de fichajes por proveedor. Para añadir uno: un módulo nuevo y registrarlo aquí."""
from app.exceptions import AppError
from app.integrations.attendance.base import (
    Importer,
    ParsedDay,
    ParsedMonth,
    ParsedSegment,
)
from app.integrations.attendance.sesame_pdf import SesamePdf
from app.utils.i18n import tr

IMPORTERS: dict[str, Importer] = {importer.provider: importer for importer in (SesamePdf(),)}


def importer_for(provider: str) -> Importer:
    if provider not in IMPORTERS:
        raise AppError(422, tr(f"Proveedor de fichajes desconocido: {provider}", f"Unknown time-clock provider: {provider}"))
    return IMPORTERS[provider]


__all__ = ["IMPORTERS", "Importer", "ParsedDay", "ParsedMonth", "ParsedSegment", "importer_for"]
