import json

import pytest
from fastapi.testclient import TestClient

from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.main import app
from app.repository import setting_repository as settings
from app.utils import crypto

H = {"x-cuadra": "1"}
PASSWORD = "una-clave-larga"


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app, base_url="http://localhost") as c:
        c.post("/api/auth/setup", json={"password": "secreta123"}, headers=H)
        yield c


def project(name, board="1"):
    return {"name": name, "color": "#112233", "active": True, "sources": [{"kind": "board", "value": board}],
            "phases": [{"start_date": "2026-01-01", "percent": 50}]}


def fill(client):
    client.post("/api/projects", json=project("Alfa", "10"), headers=H)
    client.post("/api/projects", json=project("Beta", "20"), headers=H)
    client.post("/api/calendar/days-off", json={"start_date": "2026-08-03", "end_date": "2026-08-04", "kind": "vacation", "name": "Verano"}, headers=H)
    client.post("/api/calendar/periods", json={"name": "Verano", "start_date": "2026-07-01", "end_date": "2026-08-31", "minutes_per_day": 420}, headers=H)
    client.post("/api/telework/phases", json={"start_date": "2026-01-01", "percent": 30, "window_months": 3}, headers=H)
    with SessionLocal() as db:
        settings.write(db, "jira", {"email": "yo@example.com", "token": crypto.encrypt("jira-token"), "account_id": "acc"})
        settings.write(db, "sesame_check", {"clockwork_url": "https://clock/me"})
        db.commit()


def export(client, password=PASSWORD):
    response = client.post("/api/transfer/export", json={"password": password}, headers=H)
    assert response.status_code == 200
    return response.json()


def body(file, **extra):
    return {"content": json.dumps(file), "password": PASSWORD, **extra}


def names(client):
    return sorted(p["name"] for p in client.get("/api/projects").json())


def test_the_transfer_needs_a_session():
    with TestClient(app, base_url="http://localhost") as anonymous:
        assert anonymous.post("/api/transfer/export", json={}, headers=H).status_code == 401
        assert anonymous.post("/api/transfer/import", json={"content": "{}"}, headers=H).status_code == 401


def test_the_export_carries_the_data_but_neither_the_login_password_nor_the_secrets_in_the_clear(client):
    fill(client)
    text = json.dumps(export(client))
    assert "Alfa" in text and "Verano" in text
    for forbidden in ("jira-token", "https://clock/me", "password_hash", "secreta123"):
        assert forbidden not in text


def test_a_short_file_password_is_refused(client):
    assert client.post("/api/transfer/export", json={"password": "corta"}, headers=H).status_code == 422


def test_replace_brings_everything_back_with_the_secrets_working_and_makes_a_backup(client):
    fill(client)
    file = export(client)
    for p in client.get("/api/projects").json():
        client.delete(f"/api/projects/{p['id']}", headers=H)
    client.post("/api/projects", json=project("Otro", "99"), headers=H)
    result = client.post("/api/transfer/import", json=body(file, mode="replace"), headers=H).json()
    assert result["mode"] == "replace" and result["backup"].endswith(".db")
    assert names(client) == ["Alfa", "Beta"]
    assert [d["day"] for d in client.get("/api/calendar").json()["days_off"]] == ["2026-08-03", "2026-08-04"]
    assert client.get("/api/telework").json()["phases"][0]["percent"] == 30
    with SessionLocal() as db:
        assert crypto.decrypt(settings.read(db, "jira")["token"]) == "jira-token"
        assert settings.read(db, "sesame_check")["clockwork_url"] == "https://clock/me"
    assert client.get("/api/auth/state").json()["logged_in"]       # la contraseña de acceso de este equipo sigue siendo la suya


def test_merge_adds_only_what_is_missing_and_never_overwrites(client):
    fill(client)
    file = export(client)
    client.delete("/api/calendar/days-off/1", headers=H)
    for p in client.get("/api/projects").json():
        if p["name"] == "Beta":
            client.delete(f"/api/projects/{p['id']}", headers=H)
    client.post("/api/projects", json=project("Propio", "77"), headers=H)
    result = client.post("/api/transfer/import", json=body(file, mode="merge"), headers=H).json()
    assert result["backup"] == "" and result["added"]["projects"] == 1 and result["skipped"]["projects"] == 1
    assert names(client) == ["Alfa", "Beta", "Propio"]
    assert len(client.get("/api/calendar").json()["days_off"]) == 2


def test_inspect_says_what_the_file_has_and_what_a_merge_would_do_without_changing_anything(client):
    fill(client)
    file = export(client)
    client.post("/api/projects", json=project("Propio", "77"), headers=H)
    summary = client.post("/api/transfer/inspect", json=body(file), headers=H).json()
    assert summary["has_secrets"] and summary["secrets_opened"]
    assert summary["tables"]["projects"] == {"file": 2, "current": 3, "added": 0, "skipped": 2}
    assert names(client) == ["Alfa", "Beta", "Propio"]


def test_a_wrong_password_changes_nothing(client):
    fill(client)
    file = export(client)
    wrong = {**body(file, mode="replace"), "password": "otra-distinta"}
    assert client.post("/api/transfer/import", json=wrong, headers=H).status_code == 400
    assert client.post("/api/transfer/inspect", json=wrong, headers=H).status_code == 400
    assert names(client) == ["Alfa", "Beta"]


def test_without_the_password_the_data_comes_but_the_secrets_do_not(client):
    fill(client)
    file = export(client)
    with SessionLocal() as db:
        settings.write(db, "jira", {"token": ""})
        db.commit()
    client.post("/api/transfer/import", json={**body(file, mode="replace"), "password": ""}, headers=H)
    assert names(client) == ["Alfa", "Beta"]
    with SessionLocal() as db:
        assert settings.read(db, "jira")["token"] == ""


@pytest.mark.parametrize("content", ["no es json", "{}", json.dumps({"format": "cuadra-export", "version": 99, "schema": 1, "tables": {}}),
                                     json.dumps({"format": "cuadra-export", "version": 1, "schema": 1, "tables": {"projects": [{"name": "x"}]}})])
def test_an_unusable_file_is_refused_and_nothing_changes(client, content):
    fill(client)
    response = client.post("/api/transfer/import", json={"content": content, "mode": "replace"}, headers=H)
    assert response.status_code == 422
    assert names(client) == ["Alfa", "Beta"]


def test_attendance_and_worklogs_travel_too(client, pdf, sample_text):
    month = client.post("/api/attendance/import?provider=sesame", content=pdf(sample_text), headers={**H, "content-type": "application/pdf"}).json()
    client.post(f"/api/attendance/months/{month['id']}/validate", headers=H)
    file = export(client)
    assert len(file["tables"]["attendance_days"]) == 7
    client.delete(f"/api/attendance/months/{month['id']}", headers=H)
    client.post("/api/transfer/import", json=body(file, mode="replace"), headers=H)
    months = client.get("/api/attendance/months").json()
    assert [(m["month"], m["status"]) for m in months] == [("2026-03", "validated")]
    detail = client.get(f"/api/attendance/months/{months[0]['id']}").json()
    assert len(detail["day_rows"]) == 7 and detail["day_rows"][0]["segments"]
