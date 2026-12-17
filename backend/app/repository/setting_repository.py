"""Ajustes guardados como JSON por clave. Aquí están los valores por defecto de cada clave."""
from copy import deepcopy

from sqlalchemy.orm import Session

from app.models import Setting

DEFAULTS: dict[str, dict] = {
    "workday": {"week_template": [525, 525, 525, 525, 390]},  # L-J 8h45, V 6h30
    "planning": {"under_pct": 20, "max_shift_pct": 25, "max_extra_minutes": 0},
    "preferences": {"theme": "light", "accent": "#0b5fff", "sidebar": "#0b1f3a", "language": ""},
    "jira": {"base_url": "https://lisdata.atlassian.net", "email": "", "token": "", "account_id": "", "account_name": ""},
    # Correcciones manuales del balance de jornada: {"2026-03": {"minutes": 250, "note": "..."}}
    "balance": {"adjustments": {}},
    # Comparación Jira-Sesame: minutos de diferencia a partir de los cuales un día es un desajuste, enlace opcional a
    # la hoja de tiempos de Clockwork (propio de cada usuario) y correcciones manuales por mes, como en "balance".
    "sesame_check": {"threshold_minutes": 6, "clockwork_url": "", "adjustments": {}},
    # Márgenes del teletrabajo: puntos por encima del objetivo antes de ponerse en rojo; el aviso de «muy por debajo»
    # solo aplica si el objetivo supera low_target_above y el valor está low_gap puntos por debajo.
    "telework": {"amber_margin": 5, "low_target_above": 50, "low_gap": 15},
    # Actualizaciones desde la app: comprobar al abrir (por defecto sí) y la versión que el usuario pidió no volver a ver.
    "updates": {"check_on_start": True, "dismissed_version": ""},
    "calendar": {"url": "", "keywords": ["vacaciones", "ausencia", "baja", "permiso", "festivo"]},
}


def read(db: Session, key: str) -> dict:
    row = db.get(Setting, key)
    return {**deepcopy(DEFAULTS[key]), **(row.value if row else {})}


def write(db: Session, key: str, changes: dict) -> dict:
    """Guarda los cambios sobre el valor actual. No confirma: lo hace el servicio."""
    value = {**read(db, key), **changes}
    row = db.get(Setting, key)
    if row:
        row.value = value
    else:
        db.add(Setting(key=key, value=value))
    db.flush()
    return value
