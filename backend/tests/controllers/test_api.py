"""Prueba de extremo a extremo contra SQLite y un Jira simulado."""
import json
import re
import threading
import time
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient

from app.database.base import Base
from app.database.session import engine
from app.integrations import jira_client as jira_module
from app.main import app

H = {"x-cuadra": "1"}
ME = "me"


def sync_and_wait(client):
    """La lectura de Jira corre en segundo plano: se lanza y se espera a que termine."""
    assert client.post("/api/sync", headers=H).status_code == 200
    for _ in range(200):
        status = client.get("/api/sync").json()
        if not status["running"]:
            return status
        time.sleep(0.05)
    raise AssertionError("la lectura no termina")


def issue(key, project, parent=None):
    fields = {"summary": f"Tarea {key}", "project": {"key": project, "name": f"Proyecto {project}"}}
    if parent:
        fields["parent"] = {"key": parent}
    return {"key": key, "fields": fields}


ISSUES = {i["key"]: i for i in [issue("AHS2-1", "AHS2"), issue("LF-10", "LF"), issue("LF-11", "LF", "LF-10"),
                                issue("LPG-70", "LPG", "LPG-1"),
                                issue("LPG-1", "LPG")]}
BOARD_FILTER = {"filter = 999": {"LF-10"}}  # el filtro del board no incluye subtareas


def log(i, author, started, seconds):
    return {"id": str(i), "author": {"accountId": author}, "started": started, "timeSpentSeconds": seconds}


LOGS = {
    "AHS2-1": [log(1, ME, "2026-11-02T09:00:00.000+0100", 3600), log(2, "otro", "2026-11-02T09:00:00.000+0100", 7200)],
    "LF-10": [log(3, ME, "2026-11-03T09:00:00.000+0100", 7200)],
    "LF-11": [log(4, ME, "2026-11-02T23:30:00.000+0000", 1800)],  # en Madrid ya es día 3
    "LPG-70": [log(5, ME, "2026-11-04T09:00:00.000+0100", 900)],
}


def fake_jira(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/myself"):
        return httpx.Response(200, json={"accountId": ME, "displayName": "Yo"})
    if path.endswith("/configuration"):
        return httpx.Response(200, json={"filter": {"id": "999"}})
    if path.endswith("/worklog"):
        return httpx.Response(200, json={"worklogs": LOGS[path.split("/")[-2]], "total": len(LOGS[path.split("/")[-2]])})
    jql = json.loads(request.content)["jql"]
    keys = set(ISSUES)
    if "worklogDate" in jql:
        keys &= set(LOGS)  # la épica LPG-1 no tiene horas: solo aparece al buscar padres
    inside = re.search(r"key in \(([^)]*)\)", jql)
    if inside:
        keys &= set(inside.group(1).split(","))
    if jql.startswith("filter = 999"):
        keys &= BOARD_FILTER["filter = 999"]
    # Como Jira Cloud: si ningún campo pedido tiene valor, la incidencia llega sin "fields".
    wanted = json.loads(request.content)["fields"]
    found = []
    for key in sorted(keys):
        fields = {name: value for name, value in ISSUES[key]["fields"].items() if name in wanted}
        found.append({"key": key, "fields": fields} if fields else {"key": key})
    return httpx.Response(200, json={"issues": found})


@pytest.fixture()
def client(monkeypatch):
    Base.metadata.drop_all(engine)
    original = jira_module.Jira.__init__
    monkeypatch.setattr(jira_module.Jira, "__init__",
                        lambda self, url, email, token, transport=None: original(self, url, email, token, httpx.MockTransport(fake_jira)))
    with TestClient(app, base_url="http://localhost") as c:
        yield c


def test_full_flow(client):
    assert client.get("/api/projects").status_code == 401
    assert client.post("/api/auth/setup", json={"password": "secreta123"}).status_code == 403  # sin cabecera
    assert client.post("/api/auth/setup", json={"password": "secreta123"}, headers=H).status_code == 200
    assert client.post("/api/auth/setup", json={"password": "otra-clave1"}, headers=H).status_code == 409

    bad = {"base_url": "https://evil.example.com", "email": "a@b.es", "token": "t"}
    assert client.put("/api/settings/jira", json=bad, headers=H).status_code == 422
    good = {"base_url": "https://lisdata.atlassian.net", "email": "a@b.es", "token": "t0ken-secreto"}
    saved = client.put("/api/settings/jira", json=good, headers=H)
    assert saved.status_code == 200 and "t0ken-secreto" not in saved.text
    # cambiar de sitio sin reescribir el token no está permitido
    other = {**good, "base_url": "https://otro.atlassian.net", "token": ""}
    assert client.put("/api/settings/jira", json=other, headers=H).status_code == 422

    phase = {"start_date": "2026-11-02", "end_date": None, "percent": 60}
    a = {"name": "SICAS 2.0", "color": "#0b5fff", "phases": [phase],
         "sources": [{"kind": "board", "value": "https://x.atlassian.net/jira/software/projects/L4FADS/boards/6042?filter="}]}
    b = {"name": "Aedas", "color": "#00aa77", "phases": [{**phase, "percent": 40}],
         "sources": [{"kind": "issue", "value": "ahs2-1"}]}
    assert client.post("/api/projects", json=a, headers=H).json()["sources"] == [{"kind": "board", "value": "6042"}]
    assert client.post("/api/projects", json=b, headers=H).status_code == 200
    assert client.post("/api/projects", json={**b, "name": "Dup"}, headers=H).status_code == 409
    overlap = {**b, "name": "Solape", "sources": [], "phases": [phase, {**phase, "start_date": "2026-12-01"}]}
    assert client.post("/api/projects", json=overlap, headers=H).status_code == 422

    done = sync_and_wait(client)
    assert done["error"] == "" and "registros de" in done["message"]
    week = client.get("/api/planning/week?day=2026-11-04").json()
    by_name = {p["name"]: p for p in week["projects"]}
    assert by_name["Aedas"]["logged"] == 60            # ignora las horas de otra persona
    assert by_name["SICAS 2.0"]["logged"] == 150       # incluye la subtarea heredada
    assert week["kpis"]["other"] == 15                 # People queda como interno
    assert week["other"] == [{"key": "LPG", "name": "Proyecto LPG", "minutes": 15,
                              "issues": [{"key": "LPG-70", "summary": "Tarea LPG-70", "minutes": 15}]}]  # con sus tareas
    assert by_name["Aedas"]["issues"] == [{"key": "AHS2-1", "summary": "Tarea AHS2-1", "minutes": 60}]
    assert week["days"][1]["logged"] == 150            # zona horaria de Madrid
    assert week["kpis"]["capacity"] == 2490
    cal = week["calendar"]
    assert len(cal) == 7 and sum(d["capacity"] for d in cal) == 2490 and sum(d["logged"] for d in cal) == week["kpis"]["logged"]
    assert all(d["elapsed"] for d in cal)  # semana pasada: todos los días han transcurrido

    client.post("/api/calendar/days-off", headers=H,
                json={"start_date": "2026-11-04", "end_date": "2026-11-04", "kind": "holiday"})
    client.post("/api/calendar/periods", headers=H,
                json={"name": "Navidad", "start_date": "2026-12-21", "end_date": "2027-01-05", "minutes_per_day": 420})
    assert client.get("/api/planning/week?day=2026-11-04").json()["kpis"]["capacity"] == 2490 - 525
    assert client.get("/api/planning/week?day=2026-12-24").json()["kpis"]["capacity"] == 2100

    ics = ("BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nSUMMARY:Vacaciones\r\nDTSTART;VALUE=DATE:20261109\r\n"
           "DTEND;VALUE=DATE:20261111\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nSUMMARY:Reunión\r\n"
           "DTSTART;VALUE=DATE:20261112\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
    got = client.post("/api/calendar/import", headers=H, json={"content": ics, "keywords": ["vacaciones"]})
    assert got.json()["imported"] == 2
    assert client.post("/api/calendar/import", headers=H,
                       json={"url": "https://169.254.169.254/x", "keywords": ["a"]}).status_code == 422

    report = client.get("/api/planning/report?start=2026-11-01&end=2026-11-30").json()
    assert report["logged"] == 225
    history = client.get("/api/projects/1/history").json()
    assert history["total_logged"] == 150

    # un proyecto finalizado sigue visible en sus semanas pasadas
    done = client.get("/api/projects").json()
    aedas = next(p for p in done if p["name"] == "Aedas")
    assert client.put(f"/api/projects/{aedas['id']}", json={**aedas, "active": False}, headers=H).status_code == 200
    past = client.get("/api/planning/week?day=2026-11-04").json()
    assert "Aedas" in {p["name"] for p in past["projects"]}

    client.post("/api/auth/logout", headers=H)
    assert client.get("/api/projects").status_code == 401
    assert client.post("/api/auth/login", json={"password": "mala-clave"}, headers=H).status_code == 401
    assert client.post("/api/auth/login", json={"password": "secreta123"}, headers=H).status_code == 200


def test_language(client):
    english = {**H, "x-lang": "en"}
    assert client.post("/api/auth/setup", json={"password": "secreta123"}, headers=english).status_code == 200
    # mensajes de la petición (middleware, endpoint síncrono y validador) en el idioma pedido
    assert client.post("/api/auth/login", json={"password": "otra-clave"}, headers={"x-lang": "en"}).json()["detail"] == "Request not allowed"
    assert client.post("/api/sync", headers=english).json()["detail"] == "Set up the Jira connection first."
    assert client.post("/api/sync", headers=H).json()["detail"] == "Configura primero la conexión con Jira."
    bad = {"start_date": "2026-11-05", "end_date": "2026-11-01", "kind": "vacation"}
    assert "Invalid date range" in client.post("/api/calendar/days-off", json=bad, headers=english).text

    prefs = client.get("/api/settings").json()["preferences"]
    assert prefs["language"] == ""
    saved = client.put("/api/settings/preferences", json={**prefs, "language": "en"}, headers=H)
    assert saved.json()["preferences"]["language"] == "en"


def test_workday_balance(client, monkeypatch):
    monkeypatch.setattr("app.utils.dates.today", lambda: date(2026, 11, 5))  # jueves
    client.post("/api/auth/setup", json={"password": "secreta123"}, headers=H)
    assert client.get("/api/planning/week").json()["workday_balance"] is None  # todavía sin horas
    good = {"base_url": "https://lisdata.atlassian.net", "email": "a@b.es", "token": "t0ken-secreto"}
    client.put("/api/settings/jira", json=good, headers=H)
    sync_and_wait(client)
    client.post("/api/calendar/days-off", headers=H,
                json={"start_date": "2026-01-01", "end_date": "2026-01-01", "kind": "holiday"})

    template = (525, 525, 525, 525, 390, 0, 0)
    expected = sum(template[date.fromordinal(n).weekday()]
                   for n in range(date(2026, 1, 2).toordinal(), date(2026, 11, 5).toordinal()))
    got = client.get("/api/planning/week").json()["workday_balance"]
    assert (got["since"], got["until"]) == ("2026-01-01", "2026-11-04")
    assert got["logged"] == 225                       # proyectos e internas
    assert got["capacity"] == expected                # el festivo no cuenta y hoy tampoco
    assert got["balance"] == 225 - expected
    assert len(got["months"]) == 11 and got["months"][-1]["balance"] == got["balance"]
    assert got["days_left"] == 2 and not got["next_week"]  # jueves y viernes
    assert got["per_day"] == round((expected - 225) / 2)

    # ajuste manual de un mes con horas mal imputadas
    url = "/api/planning/balance-adjustments/2026-03"
    assert client.put(url, json={"minutes": 250, "note": "Sesame completo"}, headers=H).status_code == 200
    assert client.put("/api/planning/balance-adjustments/2026-04", json={"minutes": -30}, headers=H).status_code == 200
    adjusted = client.get("/api/planning/week").json()["workday_balance"]
    march = adjusted["months"][2]
    assert (march["adjustment"], march["note"], march["difference"]) == (250, "Sesame completo", got["months"][2]["difference"])
    assert adjusted["adjustment"] == 220 and adjusted["balance"] == got["balance"] + 220
    assert adjusted["logged"] == got["logged"]  # lo leído de Jira no cambia
    assert client.put(url, json={"minutes": 0}, headers=H).status_code == 200
    assert client.get("/api/planning/week").json()["workday_balance"]["adjustment"] == -30
    assert client.put("/api/planning/balance-adjustments/2026-13", json={"minutes": 1}, headers=H).status_code == 422
    assert client.put(url, json={"minutes": 1}).status_code == 403  # sin cabecera

    monkeypatch.setattr("app.utils.dates.today", lambda: date(2026, 11, 7))  # sábado: se reparte en la semana siguiente
    weekend = client.get("/api/planning/week").json()["workday_balance"]
    assert weekend["next_week"] and weekend["days_left"] == 5

    monkeypatch.setattr("app.utils.dates.today", lambda: date(2027, 1, 1))  # cada año empieza de cero
    fresh = client.get("/api/planning/week").json()["workday_balance"]
    assert fresh["balance"] == 0 and fresh["months"] == []


def test_sync_runs_in_background_and_reports_progress(client, monkeypatch):
    client.post("/api/auth/setup", json={"password": "secreta123"}, headers=H)
    good = {"base_url": "https://x.atlassian.net", "email": "a@b.es", "token": "t0ken-secreto"}
    client.put("/api/settings/jira", json=good, headers=H)
    idle = client.get("/api/sync").json()
    assert idle["running"] is False and idle["phase"] == "idle"

    release = threading.Event()
    original = jira_module.Jira.worklogs

    def slow_worklogs(self, key, started_after_ms):
        release.wait(5)
        return original(self, key, started_after_ms)

    monkeypatch.setattr(jira_module.Jira, "worklogs", slow_worklogs)
    started = client.post("/api/sync", headers=H).json()
    assert started["running"] is True
    assert client.post("/api/sync", headers=H).status_code == 409   # no se pisa una lectura en curso
    for _ in range(100):
        working = client.get("/api/sync").json()
        if working["phase"] == "worklogs":
            break
        time.sleep(0.02)
    assert working["running"] and working["phase"] == "worklogs" and working["total"] >= 1
    release.set()
    for _ in range(200):
        finished = client.get("/api/sync").json()
        if not finished["running"]:
            break
        time.sleep(0.02)
    assert finished["running"] is False and finished["finished_at"] and finished["error"] == ""
    assert finished["done"] == finished["total"]
    assert sync_and_wait(client)["error"] == ""   # el candado se liberó: se puede volver a leer


def test_sync_can_be_cancelled_without_changing_saved_hours(client, monkeypatch):
    client.post("/api/auth/setup", json={"password": "secreta123"}, headers=H)
    good = {"base_url": "https://x.atlassian.net", "email": "a@b.es", "token": "t0ken-secreto"}
    client.put("/api/settings/jira", json=good, headers=H)
    sync_and_wait(client)
    before = client.get("/api/planning/week").json()["last_sync"]

    reached = threading.Event()
    release = threading.Event()
    original = jira_module.Jira.worklogs

    def slow_worklogs(self, key, started_after_ms):
        reached.set()
        release.wait(5)
        return original(self, key, started_after_ms)

    monkeypatch.setattr(jira_module.Jira, "worklogs", slow_worklogs)
    client.post("/api/sync", headers=H)
    assert reached.wait(5)
    assert client.delete("/api/sync", headers=H).status_code == 200
    release.set()
    for _ in range(200):
        status = client.get("/api/sync").json()
        if not status["running"]:
            break
        time.sleep(0.02)
    assert status["cancelled"] is True and status["error"] == "" and status["message"] == ""
    assert client.get("/api/planning/week").json()["last_sync"] == before   # no se guardó nada
    monkeypatch.setattr(jira_module.Jira, "worklogs", original)
    assert sync_and_wait(client)["cancelled"] is False                      # y se puede volver a leer
