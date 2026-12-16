"""Sincronización de worklogs desde Jira y reparto de las incidencias entre los proyectos."""
import threading
import time as clock
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config.settings import env
from app.database.session import SessionLocal
from app.exceptions import AppError
from app.integrations import jira_client
from app.models import Project, SyncLog, Worklog
from app.repository import project_repository, worklog_repository
from app.repository import setting_repository as settings
from app.utils import crypto
from app.utils.i18n import tr

SOURCE_KINDS = ("issue", "epic", "jql", "board", "project")  # de más a menos específico
_lock = threading.Lock()  # solo una lectura a la vez
_state_lock = threading.Lock()
_state: dict = {}
_cancel = threading.Event()


class SyncCancelled(Exception):
    """El usuario ha cancelado la lectura: no se guarda nada y los datos anteriores siguen igual."""


def _check_cancel() -> None:
    if _cancel.is_set():
        raise SyncCancelled


def _reset() -> None:
    _state.clear()
    _state.update(running=False, phase="idle", done=0, total=0, current="", worklogs=0, issues=0,
                  started=None, phase_started=None, finished_at=None, message="", error="", cancelled=False)


def _progress(**changes) -> None:
    with _state_lock:
        if "phase" in changes and changes["phase"] != _state["phase"]:
            _state["phase_started"] = clock.monotonic()
        _state.update(changes)


def status() -> dict:
    """Lo que ve la interfaz: fase, avance y una estimación del tiempo que falta."""
    with _state_lock:
        s = dict(_state)
    now = clock.monotonic()
    elapsed = int(now - s["started"]) if s["started"] and s["running"] else None
    eta = None
    if s["running"] and s["phase"] == "worklogs" and s["done"] >= 3 and s["phase_started"]:
        per_issue = (now - s["phase_started"]) / s["done"]
        eta = int(per_issue * (s["total"] - s["done"]))
    return {"running": s["running"], "phase": s["phase"], "done": s["done"], "total": s["total"],
            "current": s["current"], "worklogs": s["worklogs"], "issues": s["issues"],
            "elapsed_seconds": elapsed, "eta_seconds": eta, "finished_at": s["finished_at"],
            "message": s["message"], "error": s["error"], "cancelled": s["cancelled"],
            "cancelling": s["running"] and _cancel.is_set()}


_reset()


def client(db: Session) -> jira_client.Jira:
    cfg = settings.read(db, "jira")
    if not (cfg["email"] and cfg["token"]):
        raise AppError(400, tr("Configura primero la conexión con Jira.", "Set up the Jira connection first."))
    return jira_client.Jira(cfg["base_url"], cfg["email"], crypto.decrypt(cfg["token"]))


def chunks(items: list[str], size: int = 80):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def classify(jira: jira_client.Jira, projects: list[Project], issues: dict[str, dict]) -> tuple[dict[str, int], list[str]]:
    """Asigna cada incidencia a un proyecto. Gana el origen más específico.

    Las subtareas heredan: si ellas no encajan, se mira su padre (y el padre del padre).
    """
    warnings: list[str] = []
    chains: dict[str, list[str]] = {}
    parents = {k: (v.get("parent") or {}).get("key") for k, v in issues.items()}
    missing = sorted({p for p in parents.values() if p and p not in issues})
    for group in chunks(missing):
        for item in jira.search(f"key in ({','.join(group)})", ["parent"]):
            # Jira omite "fields" cuando ningún campo pedido tiene valor (p. ej. una épica sin padre).
            parents[item["key"]] = ((item.get("fields") or {}).get("parent") or {}).get("key")
    for key in issues:
        chain, node = [key], parents.get(key)
        while node and node not in chain and len(chain) < 4:
            chain.append(node)
            node = parents.get(node)
        chains[key] = chain

    candidates = sorted({k for chain in chains.values() for k in chain})
    assigned: dict[str, int] = {}
    rules = [(SOURCE_KINDS.index(s.kind), s.kind, s.value, p) for p in projects for s in p.sources]
    for _, kind, value, project in sorted(rules, key=lambda r: (r[0], r[3].id)):
        if kind == "issue":
            matched = {value}
        elif kind == "epic":
            matched = {value} | {k for k, parent in parents.items() if parent == value}
        else:
            try:
                if kind == "project":
                    clause = f'project = "{value}"'
                elif kind == "board":
                    clause = f"filter = {jira.board_filter_id(value)}"
                else:
                    clause = f"({value})"
                matched = set()
                for group in chunks(candidates):
                    matched |= {i["key"] for i in jira.search(f"{clause} AND key in ({','.join(group)})", ["summary"])}
            except AppError as exc:
                warnings.append(tr(f"{project.name}: no se pudo leer el origen {kind} '{value[:40]}' ({exc.message})", f"{project.name}: could not read the {kind} source '{value[:40]}' ({exc.message})"))
                continue
        for key, chain in chains.items():
            if key not in assigned and matched.intersection(chain):
                assigned[key] = project.id
    return assigned, warnings


def sync_start(db: Session, today: date) -> date:
    starts = [ph.start_date for p in project_repository.list_by_id(db) for ph in p.phases]
    return min(starts + [date(today.year, 1, 1)])


def sync(db: Session, jira: jira_client.Jira, today: date) -> str:
    """Vuelve a leer todos tus worklogs desde el inicio, así se reflejan ediciones y borrados."""
    zone = ZoneInfo(env().timezone)
    _progress(phase="connect")
    account = jira.myself()["accountId"]
    start = sync_start(db, today)
    since_ms = int(datetime.combine(start, time.min, zone).timestamp() * 1000)
    projects = project_repository.list_by_id(db)

    _progress(phase="search")
    found = jira.search(f'worklogAuthor = currentUser() AND worklogDate >= "{start:%Y-%m-%d}"',
                        ["summary", "project", "parent"])
    issues = {i["key"]: i.get("fields") or {} for i in found}
    _progress(issues=len(issues))
    # El JQL de worklogs tiene límites en incidencias muy cargadas: se revisan también las ya conocidas.
    known = worklog_repository.known_issue_keys(db)
    known |= project_repository.issue_source_keys(projects)
    for group in chunks(sorted(known - set(issues))):
        _check_cancel()
        try:
            extra = jira.search(f"key in ({','.join(group)})", ["summary", "project", "parent"])
        except AppError:  # alguna clave borrada o sin acceso: se consultan una a una
            extra = []
            for key in group:
                try:
                    extra += jira.search(f"key = {key}", ["summary", "project", "parent"])
                except AppError:
                    pass
        issues.update({i["key"]: i.get("fields") or {} for i in extra})
        _progress(issues=len(issues))

    rows: dict[str, Worklog] = {}
    with_hours: dict[str, dict] = {}
    _progress(phase="worklogs", done=0, total=len(issues))
    for number, (key, fields) in enumerate(issues.items(), start=1):
        _check_cancel()
        _progress(current=key, done=number - 1)
        for entry in jira.worklogs(key, since_ms - 1):
            if entry.get("author", {}).get("accountId") != account:
                continue
            day = datetime.strptime(entry["started"], "%Y-%m-%dT%H:%M:%S.%f%z").astimezone(zone).date()
            if day < start:
                continue
            with_hours[key] = fields
            project = fields.get("project") or {}
            rows[entry["id"]] = Worklog(
                id=entry["id"], issue_key=key, issue_summary=(fields.get("summary") or "")[:500],
                jira_project_key=project.get("key", ""), jira_project_name=project.get("name", "")[:200],
                day=day, seconds=entry["timeSpentSeconds"])
        _progress(done=number, worklogs=len(rows))

    _check_cancel()
    _progress(phase="classify", current="")
    assigned, warnings = classify(jira, projects, with_hours)
    for row in rows.values():
        row.project_id = assigned.get(row.issue_key)

    # Solo se sustituye lo guardado cuando toda la lectura ha ido bien.
    _check_cancel()
    _progress(phase="save")
    worklog_repository.replace_all(db, list(rows.values()))
    message = tr(f"{len(rows)} registros de {len(with_hours)} incidencias desde {start:%d/%m/%Y}.",
                 f"{len(rows)} worklogs from {len(with_hours)} issues since {start:%d/%m/%Y}.")
    if warnings:
        message += tr(" Avisos: ", " Warnings: ") + " | ".join(warnings)
    worklog_repository.add_sync_log(db, SyncLog(at=datetime.now(zone).replace(tzinfo=None), ok=not warnings, message=message[:1000]))
    db.commit()
    return message


def _background(jira: jira_client.Jira, today: date) -> None:
    try:
        with SessionLocal() as db:
            message = sync(db, jira, today)
        _progress(message=message)
    except SyncCancelled:
        _progress(cancelled=True)
    except AppError as exc:
        _progress(error=exc.message)
    except Exception:  # la lectura no debe dejar el candado cogido ni la interfaz esperando
        _progress(error=tr("Error inesperado al leer Jira", "Unexpected error while reading Jira"))
    finally:
        with _state_lock:  # terminar y soltar el candado a la vez: quien ve "terminado" ya puede lanzar otra
            _state.update(running=False, phase="idle", current="",
                          finished_at=datetime.now(ZoneInfo(env().timezone)).isoformat())
            _lock.release()


def start(db: Session, today: date) -> dict:
    """Lanza la lectura en segundo plano: sigue aunque la interfaz cambie de pantalla."""
    if not _lock.acquire(blocking=False):
        raise AppError(409, tr("Ya hay una sincronización en curso", "A sync is already running"))
    try:
        jira = client(db)  # si falta la configuración se avisa ahora, no en segundo plano
        _reset()
        _cancel.clear()
        _progress(running=True, phase="connect", started=clock.monotonic())
        threading.Thread(target=_background, args=(jira, today), daemon=True).start()
    except BaseException:
        _lock.release()
        raise
    return status()


def cancel() -> dict:
    """Pide parar: la lectura se detiene al terminar la petición en curso a Jira."""
    _cancel.set()
    return status()
