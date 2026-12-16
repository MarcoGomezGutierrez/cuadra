from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.database.base import Base
from app.database.session import engine
from app.main import app
from app.utils import dates

H = {"x-cuadra": "1"}
RAW = {**H, "content-type": "application/pdf"}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(dates, "today", lambda: date(2026, 3, 11))
    Base.metadata.drop_all(engine)
    with TestClient(app, base_url="http://localhost") as c:
        c.post("/api/auth/setup", json={"password": "secreta123"}, headers=H)
        yield c


def phase(start, end=None, percent=30, window=3):
    return {"start_date": start, "end_date": end, "percent": percent, "window_months": window}


def test_without_data_there_is_a_default_phase_and_nothing_to_recommend(client):
    state = client.get("/api/telework").json()
    assert (state["available"], state["default_phase"], state["target"], state["window_months"]) == (False, True, 30.0, 3)
    assert state["missing_months"] == [] and state["phases"] == []


def test_opening_a_phase_closes_the_previous_open_one(client):
    client.post("/api/telework/phases", json=phase("2026-01-01"), headers=H)
    state = client.post("/api/telework/phases", json=phase("2026-04-01", percent=40, window=6), headers=H).json()
    assert [(p["start_date"], p["end_date"]) for p in state["phases"]] == [("2026-01-01", "2026-03-31"), ("2026-04-01", None)]
    assert state["default_phase"] is False and state["target"] == 30   # hoy (11-mar) vale la primera


def test_phases_cannot_overlap_and_are_validated(client):
    client.post("/api/telework/phases", json=phase("2026-01-01", "2026-03-31"), headers=H)
    assert client.post("/api/telework/phases", json=phase("2026-03-01"), headers=H).status_code == 409
    assert client.post("/api/telework/phases", json=phase("2026-02-01", "2026-01-01"), headers=H).status_code == 422
    assert client.post("/api/telework/phases", json=phase("2026-05-01", percent=120), headers=H).status_code == 422
    assert client.post("/api/telework/phases", json=phase("2026-05-01", window=0), headers=H).status_code == 422


def test_delete_a_phase(client):
    state = client.post("/api/telework/phases", json=phase("2026-01-01"), headers=H).json()
    assert client.delete(f"/api/telework/phases/{state['phases'][0]['id']}", headers=H).json()["phases"] == []
    assert client.delete("/api/telework/phases/999", headers=H).status_code == 404


def test_thresholds_are_saved(client):
    state = client.put("/api/telework/thresholds", json={"amber_margin": 10, "low_target_above": 60, "low_gap": 20}, headers=H).json()
    assert state["thresholds"] == {"amber_margin": 10, "low_target_above": 60, "low_gap": 20}
    assert client.put("/api/telework/thresholds", json={"amber_margin": -1, "low_target_above": 60, "low_gap": 20}, headers=H).status_code == 422


def test_only_validated_months_count(client, pdf, sample_text):
    month_id = client.post("/api/attendance/import?provider=sesame", content=pdf(sample_text), headers=RAW).json()["id"]
    assert client.get("/api/telework").json()["available"] is False      # un borrador no cuenta
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    state = client.get("/api/telework").json()
    assert state["available"] is True
    assert (state["worked"], state["telework"], state["possible_telework"]) == (1445, 195, 530)
    assert state["missing_months"] == ["2026-01", "2026-02"]


def test_the_open_day_and_days_off_are_not_worked_time(client, pdf, sample_text):
    month_id = client.post("/api/attendance/import?provider=sesame", content=pdf(sample_text), headers=RAW).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    state = client.get("/api/telework").json()
    assert state["worked"] == 525 + 530 + 390     # sin el día abierto, las vacaciones ni el festivo


def test_the_range_analysis_uses_validated_months_only_and_checks_the_dates(client, pdf, sample_text):
    month = client.post("/api/attendance/import?provider=sesame", content=pdf(sample_text), headers=RAW).json()
    url = "/api/telework/range?start=2026-03-01&end=2026-03-31"
    assert client.get(url).json()["available"] is False  # un borrador todavía no cuenta
    client.post(f"/api/attendance/months/{month['id']}/validate", headers=H)
    r = client.get(url).json()
    assert r["available"] and r["unit"] == "day" and r["telework"] == 195 and r["possible_telework"] == 530
    assert r["worked"] == r["onsite"] + r["telework"] + r["possible_telework"] and r["pending_days"] == 1
    assert client.get("/api/telework/range?start=2026-03-01&end=2026-03-07").json()["worked"] == 1445
    assert client.get("/api/telework/range?start=2026-03-31&end=2026-03-01").status_code == 422
    assert client.get("/api/telework/range?start=2020-01-01&end=2026-03-01").status_code == 422
    assert client.get("/api/telework/range?start=hoy&end=2026-03-01").status_code == 422


def test_a_month_fully_in_telework_is_100_percent_even_if_the_pdf_total_has_a_rounding_minute(client, pdf, sample_text):
    from app.database.session import SessionLocal
    from app.models import AttendanceDay
    month = client.post("/api/attendance/import?provider=sesame", content=pdf(sample_text), headers=RAW).json()
    client.post(f"/api/attendance/months/{month['id']}/validate", headers=H)
    with SessionLocal() as db:
        for d in db.query(AttendanceDay).filter(AttendanceDay.kind == "none", AttendanceDay.worked_minutes > 0):
            d.telework_minutes, d.onsite_minutes, d.possible_telework_minutes = d.worked_minutes - 1, 0, 0
        db.commit()
    r = client.get("/api/telework/range?start=2026-03-01&end=2026-03-31").json()
    assert r["percent_used"] == 100.0 and r["onsite"] == 0


def test_the_jira_sesame_check_has_its_own_threshold_link_and_adjustments(client):
    check = client.get("/api/settings").json()["sesame_check"]
    assert check == {"threshold_minutes": 6, "clockwork_url": ""}
    r = client.put("/api/settings/sesame-check", json={"threshold_minutes": 10, "clockwork_url": "ftp://x"}, headers=H)
    assert r.status_code == 422
    ok = client.put("/api/settings/sesame-check", json={"threshold_minutes": 10, "clockwork_url": " https://example.test/clock "}, headers=H)
    assert ok.json()["sesame_check"] == {"threshold_minutes": 10, "clockwork_url": "https://example.test/clock"}
    assert client.put("/api/planning/sesame-adjustments/2026-03", json={"minutes": 30, "note": "x"}, headers=H).status_code == 200
    assert client.get("/api/settings").json()["sesame_check"]["threshold_minutes"] == 10


def test_phases_are_listed_chronologically_even_if_created_out_of_order(client):
    client.post("/api/telework/phases", json=phase("2026-07-01", "2026-09-30"), headers=H)
    client.post("/api/telework/phases", json=phase("2026-01-01", "2026-03-31"), headers=H)
    state = client.post("/api/telework/phases", json=phase("2026-04-01", "2026-06-30"), headers=H).json()
    assert [p["start_date"] for p in state["phases"]] == ["2026-01-01", "2026-04-01", "2026-07-01"]


def test_a_phase_can_be_edited_but_not_into_another_one(client):
    client.post("/api/telework/phases", json=phase("2026-01-14", "2026-04-30"), headers=H)
    second = client.post("/api/telework/phases", json=phase("2026-05-14", "2026-06-30", 80, 2), headers=H).json()["phases"][1]
    first = client.get("/api/telework").json()["phases"][0]
    edited = client.put(f"/api/telework/phases/{first['id']}", json=phase("2026-01-01", "2026-04-30", 35), headers=H).json()
    assert (edited["phases"][0]["start_date"], edited["phases"][0]["percent"]) == ("2026-01-01", 35)
    assert edited["phases"][1]["percent"] == 80   # las demás no se tocan
    clash = client.put(f"/api/telework/phases/{second['id']}", json=phase("2026-04-15", "2026-06-30", 80, 2), headers=H)
    assert clash.status_code == 409
    assert client.put("/api/telework/phases/999", json=phase("2026-01-01"), headers=H).status_code == 404
    same = client.put(f"/api/telework/phases/{second['id']}", json=phase("2026-05-14", "2026-06-30", 70, 2), headers=H)
    assert same.status_code == 200   # no choca consigo misma


def test_a_bounded_phase_inside_an_open_one_is_refused_and_leaves_everything_as_it_was(client):
    first = client.post("/api/telework/phases", json=phase("2026-01-01"), headers=H).json()["phases"][0]
    refused = client.post("/api/telework/phases", json=phase("2026-06-01", "2026-06-30", 80), headers=H)
    assert refused.status_code == 409 and refused.json()["code"] == "phase_inside_open"
    assert "01/01/2026" in refused.json()["detail"]
    state = client.get("/api/telework").json()
    assert [(p["start_date"], p["end_date"]) for p in state["phases"]] == [("2026-01-01", None)]   # la abierta no se ha cortado
    # el camino que se indica: acotar la abierta y añadir después la nueva y la siguiente
    client.put(f"/api/telework/phases/{first['id']}", json=phase("2026-01-01", "2026-05-31"), headers=H)
    assert client.post("/api/telework/phases", json=phase("2026-06-01", "2026-06-30", 80), headers=H).status_code == 200
    final = client.post("/api/telework/phases", json=phase("2026-07-01"), headers=H).json()
    assert [(p["start_date"], p["end_date"], p["percent"]) for p in final["phases"]] == [
        ("2026-01-01", "2026-05-31", 30), ("2026-06-01", "2026-06-30", 80), ("2026-07-01", None, 30)]
