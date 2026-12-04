"""Cliente de solo lectura para Jira Cloud y sincronización de worklogs."""
import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import httpx
from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import settings_store
from .config import env
from .i18n import tr
from .models import Project, SyncLog, Worklog
from .security import decrypt

BASE_URL = re.compile(r"^https://[a-z0-9][a-z0-9-]*\.atlassian\.net$")
ISSUE_KEY = re.compile(r"^[A-Z][A-Z0-9_]+-\d+$")
PROJECT_KEY = re.compile(r"^[A-Z][A-Z0-9_]+$")
KINDS = ("issue", "epic", "jql", "board", "project")  # de más a menos específico


def parse_source(kind: str, value: str) -> str:
    """Acepta una clave, un id o la URL pegada desde el navegador y devuelve el valor canónico."""
    value = value.strip()
    if kind == "board":
        found = re.search(r"/boards/(\d+)", value) or re.fullmatch(r"(\d+)", value)
        if found:
            return found.group(1)
    elif kind in ("issue", "epic"):
        found = re.search(r"(?:/browse/|selectedIssue=)([A-Za-z][A-Za-z0-9_]+-\d+)", value)
        key = (found.group(1) if found else value).upper()
        if ISSUE_KEY.match(key):
            return key
    elif kind == "project":
        found = re.search(r"/projects/([A-Za-z][A-Za-z0-9_]+)", value)
        key = (found.group(1) if found else value).upper()
        if PROJECT_KEY.match(key):
            return key
    elif kind == "jql":
        if value and not re.search(r"\border\s+by\b", value, re.I):
            return value
    raise HTTPException(422, tr(f"Valor no válido para el origen de tipo '{kind}': {value[:80]}", f"Invalid value for a '{kind}' source: {value[:80]}"))


class Jira:
    def __init__(self, base_url: str, email: str, token: str, transport: httpx.BaseTransport | None = None):
        if not BASE_URL.match(base_url):
            raise HTTPException(422, tr("La URL de Jira debe ser https://<tu-sitio>.atlassian.net", "The Jira URL must be https://<your-site>.atlassian.net"))
        self.http = httpx.Client(base_url=base_url, auth=(email, token), timeout=30, transport=transport,
                                 headers={"Accept": "application/json"})

    def request(self, method: str, path: str, **kwargs) -> dict:
        try:
            response = self.http.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise HTTPException(502, tr("No se ha podido conectar con Jira.", "Could not connect to Jira.")) from exc
        if response.status_code == 401:
            raise HTTPException(400, tr("Jira rechaza las credenciales. Revisa el email y el API token (caducan).", "Jira rejects the credentials. Check the email and the API token (they expire)."))
        if response.status_code >= 400:
            try:
                detail = "; ".join(response.json().get("errorMessages", []))
            except ValueError:
                detail = ""
            raise HTTPException(502, tr(f"Jira respondió {response.status_code}. {detail}", f"Jira answered {response.status_code}. {detail}")[:400])
        return response.json()

    def myself(self) -> dict:
        return self.request("GET", "/rest/api/3/myself")

    def search(self, jql: str, fields: list[str]) -> list[dict]:
        issues, token = [], None
        while True:
            body = {"jql": jql, "fields": fields, "maxResults": 100}
            if token:
                body["nextPageToken"] = token
            page = self.request("POST", "/rest/api/3/search/jql", json=body)
            issues += page.get("issues", [])
            token = page.get("nextPageToken")
            if not token:
                return issues

    def worklogs(self, key: str, started_after_ms: int) -> list[dict]:
        out, start = [], 0
        while True:
            page = self.request("GET", f"/rest/api/3/issue/{key}/worklog",
                                params={"startAt": start, "maxResults": 1000, "startedAfter": started_after_ms})
            items = page.get("worklogs", [])
            out += items
            start += len(items)
            if not items or start >= page.get("total", 0):
                return out

    def board_filter_id(self, board_id: str) -> str:
        return str(self.request("GET", f"/rest/agile/1.0/board/{int(board_id)}/configuration")["filter"]["id"])


def client(db: Session) -> Jira:
    cfg = settings_store.read(db, "jira")
    if not (cfg["email"] and cfg["token"]):
        raise HTTPException(400, tr("Configura primero la conexión con Jira.", "Set up the Jira connection first."))
    return Jira(cfg["base_url"], cfg["email"], decrypt(cfg["token"]))


def chunks(items: list[str], size: int = 80):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def classify(jira: Jira, projects: list[Project], issues: dict[str, dict]) -> tuple[dict[str, int], list[str]]:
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
    rules = [(KINDS.index(s.kind), s.kind, s.value, p) for p in projects for s in p.sources]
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
            except HTTPException as exc:
                warnings.append(tr(f"{project.name}: no se pudo leer el origen {kind} '{value[:40]}' ({exc.detail})", f"{project.name}: could not read the {kind} source '{value[:40]}' ({exc.detail})"))
                continue
        for key, chain in chains.items():
            if key not in assigned and matched.intersection(chain):
                assigned[key] = project.id
    return assigned, warnings


def sync_start(db: Session, today: date) -> date:
    starts = [ph.start_date for p in db.scalars(select(Project)) for ph in p.phases]
    return min(starts + [date(today.year, 1, 1)])


def sync(db: Session, jira: Jira, today: date) -> str:
    """Vuelve a leer todos tus worklogs desde el inicio, así se reflejan ediciones y borrados."""
    zone = ZoneInfo(env().timezone)
    account = jira.myself()["accountId"]
    start = sync_start(db, today)
    since_ms = int(datetime.combine(start, time.min, zone).timestamp() * 1000)
    projects = list(db.scalars(select(Project).order_by(Project.id)))

    found = jira.search(f'worklogAuthor = currentUser() AND worklogDate >= "{start:%Y-%m-%d}"',
                        ["summary", "project", "parent"])
    issues = {i["key"]: i.get("fields") or {} for i in found}
    # El JQL de worklogs tiene límites en incidencias muy cargadas: se revisan también las ya conocidas.
    known = set(db.scalars(select(Worklog.issue_key).distinct()))
    known |= {s.value for p in projects for s in p.sources if s.kind == "issue"}
    for group in chunks(sorted(known - set(issues))):
        try:
            extra = jira.search(f"key in ({','.join(group)})", ["summary", "project", "parent"])
        except HTTPException:  # alguna clave borrada o sin acceso: se consultan una a una
            extra = []
            for key in group:
                try:
                    extra += jira.search(f"key = {key}", ["summary", "project", "parent"])
                except HTTPException:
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
    db.execute(delete(Worklog))
    db.add_all(rows.values())
    message = tr(f"{len(rows)} registros de {len(with_hours)} incidencias desde {start:%d/%m/%Y}.",
                 f"{len(rows)} worklogs from {len(with_hours)} issues since {start:%d/%m/%Y}.")
    if warnings:
        message += tr(" Avisos: ", " Warnings: ") + " | ".join(warnings)
    db.add(SyncLog(at=datetime.now(zone).replace(tzinfo=None), ok=not warnings, message=message[:1000]))
    db.commit()
    return message
