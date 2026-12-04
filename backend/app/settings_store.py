from copy import deepcopy

from sqlalchemy.orm import Session

from .models import Setting

DEFAULTS: dict[str, dict] = {
    "workday": {"week_template": [525, 525, 525, 525, 390]},  # L-J 8h45, V 6h30
    "planning": {"under_pct": 20, "max_shift_pct": 25, "max_extra_minutes": 0},
    "preferences": {"theme": "light", "accent": "#0b5fff", "sidebar": "#0b1f3a", "language": ""},
    "jira": {"base_url": "https://lisdata.atlassian.net", "email": "", "token": "", "account_id": "", "account_name": ""},
    # Correcciones manuales del balance de jornada: {"2026-03": {"minutes": 250, "note": "..."}}
    "balance": {"adjustments": {}},
    "calendar": {"url": "", "keywords": ["vacaciones", "ausencia", "baja", "permiso", "festivo"]},
}


def read(db: Session, key: str) -> dict:
    row = db.get(Setting, key)
    return {**deepcopy(DEFAULTS[key]), **(row.value if row else {})}


def write(db: Session, key: str, changes: dict) -> dict:
    value = {**read(db, key), **changes}
    row = db.get(Setting, key)
    if row:
        row.value = value
    else:
        db.add(Setting(key=key, value=value))
    db.commit()
    return value
