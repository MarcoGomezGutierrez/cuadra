"""Sincronización de worklogs desde Jira y reparto de las incidencias entre los proyectos."""
import threading
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config.settings import env
from app.exceptions import AppError
from app.integrations import jira_client
from app.models import Project, SyncLog, Worklog
from app.repository import project_repository, worklog_repository
from app.repository import setting_repository as settings
from app.utils import crypto
from app.utils.i18n import tr

SOURCE_KINDS = ("issue", "epic", "jql", "board", "project")  # de más a menos específico
_lock = threading.Lock()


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
    account = jira.myself()["accountId"]
    start = sync_start(db, today)
    since_ms = int(datetime.combine(start, time.min, zone).timestamp() * 1000)
    projects = project_repository.list_by_id(db)

    found = jira.search(f'worklogAuthor = currentUser() AND worklogDate >= "{start:%Y-%m-%d}"',
                        ["summary", "project", "parent"])
    issues = {i["key"]: i.get("fields") or {} for i in found}
    # El JQL de worklogs tiene límites en incidencias muy cargadas: se revisan también las ya conocidas.
    known = worklog_repository.known_issue_keys(db)
    known |= project_repository.issue_source_keys(projects)
    for group in chunks(sorted(known - set(issues))):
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

    rows: dict[str, Worklog] = {}
    with_hours: dict[str, dict] = {}
    for key, fields in issues.items():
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

    assigned, warnings = classify(jira, projects, with_hours)
    for row in rows.values():
        row.project_id = assigned.get(row.issue_key)

    # Solo se sustituye lo guardado cuando toda la lectura ha ido bien.
    worklog_repository.replace_all(db, list(rows.values()))
    message = tr(f"{len(rows)} registros de {len(with_hours)} incidencias desde {start:%d/%m/%Y}.",
                 f"{len(rows)} worklogs from {len(with_hours)} issues since {start:%d/%m/%Y}.")
    if warnings:
        message += tr(" Avisos: ", " Warnings: ") + " | ".join(warnings)
    worklog_repository.add_sync_log(db, SyncLog(at=datetime.now(zone).replace(tzinfo=None), ok=not warnings, message=message[:1000]))
    db.commit()
    return message


def run(db: Session, today: date) -> str:
    """Una sola sincronización a la vez."""
    if not _lock.acquire(blocking=False):
        raise AppError(409, tr("Ya hay una sincronización en curso", "A sync is already running"))
    try:
        return sync(db, client(db), today)
    finally:
        _lock.release()
