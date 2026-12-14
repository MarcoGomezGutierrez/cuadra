"""Cliente de solo lectura para Jira Cloud. Solo habla con Jira: sin base de datos ni reglas de negocio."""
import re

import httpx

from app.exceptions import AppError
from app.utils.i18n import tr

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
    raise AppError(422, tr(f"Valor no válido para el origen de tipo '{kind}': {value[:80]}", f"Invalid value for a '{kind}' source: {value[:80]}"))


class Jira:
    def __init__(self, base_url: str, email: str, token: str, transport: httpx.BaseTransport | None = None):
        if not BASE_URL.match(base_url):
            raise AppError(422, tr("La URL de Jira debe ser https://<tu-sitio>.atlassian.net", "The Jira URL must be https://<your-site>.atlassian.net"))
        self.http = httpx.Client(base_url=base_url, auth=(email, token), timeout=30, transport=transport,
                                 headers={"Accept": "application/json"})

    def request(self, method: str, path: str, **kwargs) -> dict:
        try:
            response = self.http.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise AppError(502, tr("No se ha podido conectar con Jira.", "Could not connect to Jira.")) from exc
        if response.status_code == 401:
            raise AppError(400, tr("Jira rechaza las credenciales. Revisa el email y el API token (caducan).", "Jira rejects the credentials. Check the email and the API token (they expire)."))
        if response.status_code >= 400:
            try:
                detail = "; ".join(response.json().get("errorMessages", []))
            except ValueError:
                detail = ""
            raise AppError(502, tr(f"Jira respondió {response.status_code}. {detail}", f"Jira answered {response.status_code}. {detail}")[:400])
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
