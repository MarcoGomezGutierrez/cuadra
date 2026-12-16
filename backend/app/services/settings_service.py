"""Ajustes de la aplicación: jornada, planificación, preferencias, conexión con Jira y ajustes del balance."""
from sqlalchemy.orm import Session

from app.exceptions import AppError
from app.integrations import jira_client
from app.repository import setting_repository as settings
from app.schemas.settings import (
    BalanceAdjustment,
    JiraIn,
    Planning,
    Preferences,
    SesameCheckIn,
    Workday,
)
from app.utils import crypto
from app.utils.i18n import tr


def current(db: Session) -> dict:
    j = settings.read(db, "jira")
    c = settings.read(db, "calendar")
    check = settings.read(db, "sesame_check")
    return {
        "workday": settings.read(db, "workday"),
        "planning": settings.read(db, "planning"),
        "preferences": settings.read(db, "preferences"),
        "jira": {"base_url": j["base_url"], "email": j["email"], "has_token": bool(j["token"]),
                 "account_name": j["account_name"]},
        "calendar": {"has_url": bool(c["url"]), "keywords": c["keywords"]},
        "sesame_check": {"threshold_minutes": check["threshold_minutes"], "clockwork_url": check["clockwork_url"]},
    }


def _save(db: Session, key: str, body: Workday | Planning | Preferences) -> dict:
    settings.write(db, key, body.model_dump())
    db.commit()
    return current(db)


def save_workday(db: Session, body: Workday) -> dict:
    return _save(db, "workday", body)


def save_planning(db: Session, body: Planning) -> dict:
    return _save(db, "planning", body)


def save_preferences(db: Session, body: Preferences) -> dict:
    return _save(db, "preferences", body)


def save_jira(db: Session, body: JiraIn) -> dict:
    stored = settings.read(db, "jira")
    base_url = body.base_url.strip().rstrip("/")
    # Si cambia el sitio o el email hay que escribir el token otra vez: nunca se reenvía a otro destino.
    same = base_url == stored["base_url"] and body.email.strip() == stored["email"]
    token = body.token.strip() or (crypto.decrypt(stored["token"]) if stored["token"] and same else "")
    if not token:
        raise AppError(422, tr("Introduce el API token", "Enter the API token"))
    me = jira_client.Jira(base_url, body.email.strip(), token).myself()
    settings.write(db, "jira", {"base_url": base_url, "email": body.email.strip(),
                                "token": crypto.encrypt(token), "account_id": me["accountId"],
                                "account_name": me.get("displayName", "")})
    db.commit()
    return current(db)


def save_sesame_check(db: Session, body: SesameCheckIn) -> dict:
    settings.write(db, "sesame_check", body.model_dump())
    db.commit()
    return current(db)


def save_balance_adjustment(db: Session, month: str, body: BalanceAdjustment, key: str = "balance") -> None:
    """Corrige el balance de un mes (horas mal imputadas que ya no se pueden cambiar en Jira).
    key: "balance" (jornada) o "sesame_check" (comparación con los fichajes), cada uno con sus ajustes."""
    adjustments = dict(settings.read(db, key)["adjustments"])
    if body.minutes:
        adjustments[month] = {"minutes": body.minutes, "note": body.note.strip()}
    else:
        adjustments.pop(month, None)
    settings.write(db, key, {"adjustments": adjustments})
    db.commit()
