import pytest
from fastapi.testclient import TestClient

from app.database.base import Base
from app.database.session import engine
from app.main import app

H = {"x-cuadra": "1"}
RAW = {**H, "content-type": "application/pdf"}


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app, base_url="http://localhost") as c:
        c.post("/api/auth/setup", json={"password": "secreta123"}, headers=H)
        yield c


def upload(client, data, headers=RAW, provider="sesame"):
    return client.post(f"/api/attendance/import?provider={provider}", content=data, headers=headers)


def test_import_creates_a_draft_with_the_month_summary(client, pdf, sample_text):
    response = upload(client, pdf(sample_text))
    assert response.status_code == 200
    month = response.json()
    assert (month["provider"], month["month"], month["status"], month["ignored"]) == ("sesame", "2026-03", "draft", False)
    assert (month["theoretical"], month["worked"], month["balance"], month["accumulated"]) == (1965, 1445, -520, 70)
    assert month["days"] == 6 and month["open_days"] == 1 and (month["vacations"], month["holidays"]) == (2, 1)
    assert not month["balance_reliable"] and month["accumulated_adjusted"] == 70 + 525  # el día abierto cuenta como falta
    assert (month["onsite"], month["telework"], month["possible_telework"]) == (330 + 390, 195, 530)
    assert client.get("/api/attendance/months").json()[0]["id"] == month["id"]


def test_month_detail_lists_days_and_segments(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    detail = client.get(f"/api/attendance/months/{month_id}").json()
    days = {d["day"]: d for d in detail["day_rows"]}
    assert list(days) == ["2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-06", "2026-03-09", "2026-03-10"]
    assert [(s["label"], s["classification"]) for s in days["2026-03-02"]["segments"]] == [("Normal", "onsite"), ("Teletrabajo", "telework")]
    assert days["2026-03-03"]["possible_telework"] == 530 and days["2026-03-10"]["open"]
    assert days["2026-03-04"]["kind"] == "vacation" and days["2026-03-02"]["first_in"] == "07:30"
    assert client.get("/api/attendance/months/999").status_code == 404


def test_validate_then_upload_again_keeps_the_validated_month_until_the_new_one_is_validated(client, pdf, sample_text):
    first = upload(client, pdf(sample_text)).json()["id"]
    assert client.post(f"/api/attendance/months/{first}/validate", headers=H).json()["status"] == "validated"
    assert client.post(f"/api/attendance/months/{first}/validate", headers=H).status_code == 409

    newer = sample_text.replace("10/03/2026 a las 08:00", "11/03/2026 a las 09:00")
    second = upload(client, pdf(newer)).json()
    assert second["status"] == "draft" and second["replaces_validated"] is True and second["id"] != first
    states = sorted((m["id"], m["status"]) for m in client.get("/api/attendance/months").json())
    assert states == [(first, "validated"), (second["id"], "draft")]

    client.post(f"/api/attendance/months/{second['id']}/validate", headers=H)
    assert [m["status"] for m in client.get("/api/attendance/months").json()] == ["validated"]
    assert client.get(f"/api/attendance/months/{first}").status_code == 404


def test_the_same_month_twice_keeps_the_most_recent_generation(client, pdf, sample_text):
    newer = upload(client, pdf(sample_text.replace("08:00 (CET)", "09:30 (CET)"))).json()
    older = upload(client, pdf(sample_text)).json()
    assert older["ignored"] is True and older["id"] == newer["id"]
    again = upload(client, pdf(sample_text.replace("08:00 (CET)", "10:00 (CET)"))).json()
    assert again["ignored"] is False and len(client.get("/api/attendance/months").json()) == 1


def test_discard_removes_the_month_with_its_days(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    assert client.delete(f"/api/attendance/months/{month_id}", headers=H).status_code == 200
    assert client.get("/api/attendance/months").json() == []
    assert client.delete(f"/api/attendance/months/{month_id}", headers=H).status_code == 404


def test_invalid_files_are_refused_with_a_clear_message(client, pdf):
    refused = upload(client, b"no soy un pdf")
    assert refused.status_code == 422 and "no es un PDF válido de Sesame" in refused.json()["detail"]
    assert upload(client, pdf("Una factura\nTotal 10 EUR")).status_code == 422
    english = upload(client, b"no soy un pdf", headers={**RAW, "x-lang": "en"})
    assert english.json()["detail"] == "This is not a valid Sesame PDF."
    assert upload(client, b"x", provider="otro").status_code == 422
    assert upload(client, b"x" * (25 * 1024 * 1024 + 1)).status_code == 413
    assert client.get("/api/attendance/months").json() == []


def test_attendance_needs_a_session_and_the_app_header(client, pdf, sample_text):
    assert client.post("/api/attendance/import", content=pdf(sample_text)).status_code == 403    # sin cabecera
    client.post("/api/auth/logout", headers=H)
    assert client.get("/api/attendance/months").status_code == 401
    assert upload(client, pdf(sample_text)).status_code == 401


def add_day_off(client, day, kind, origin="manual", name=""):
    client.post("/api/calendar/days-off", json={"start_date": day, "end_date": day, "kind": kind, "name": name, "fraction": 1}, headers=H)
    if origin != "manual":
        from app.database.session import SessionLocal
        from app.models import DayOff
        with SessionLocal() as db:
            db.query(DayOff).filter(DayOff.day == __import__("datetime").date.fromisoformat(day)).update({"origin": origin})
            db.commit()


def calendar_days(client):
    return {d["day"]: (d["kind"], d["origin"]) for d in client.get("/api/calendar").json()["days_off"]}


def test_detail_compares_the_month_with_the_manual_calendar(client, pdf, sample_text):
    add_day_off(client, "2026-03-04", "vacation")   # coincide con el PDF
    add_day_off(client, "2026-03-09", "vacation")   # el PDF dice festivo
    add_day_off(client, "2026-03-06", "absence")    # el PDF dice que trabajó
    month_id = upload(client, pdf(sample_text)).json()["id"]
    rows = {r["day"]: r for r in client.get(f"/api/attendance/months/{month_id}").json()["calendar"]}
    assert (rows["2026-03-04"]["state"], rows["2026-03-05"]["state"]) == ("same", "imported_only")
    assert (rows["2026-03-09"]["state"], rows["2026-03-09"]["imported"], rows["2026-03-09"]["manual"]) == ("different", "holiday", "vacation")
    assert (rows["2026-03-06"]["state"], rows["2026-03-06"]["default"]) == ("manual_only", "manual")


def test_validate_applies_the_pdf_to_the_calendar_and_respects_the_choices(client, pdf, sample_text):
    add_day_off(client, "2026-03-04", "vacation")
    add_day_off(client, "2026-03-09", "vacation")
    add_day_off(client, "2026-03-06", "absence")
    month_id = upload(client, pdf(sample_text)).json()["id"]
    assert client.post(f"/api/attendance/months/{month_id}/validate", json={"choices": {"2026-03-09": "manual"}}, headers=H).status_code == 200
    assert calendar_days(client) == {"2026-03-04": ("vacation", "sesame"), "2026-03-05": ("vacation", "sesame"),
                                     "2026-03-09": ("vacation", "manual"), "2026-03-06": ("absence", "manual")}


def test_a_strike_day_is_imported_and_validated_as_an_absence_in_the_calendar(client, pdf, sample_text):
    text = sample_text.replace("Lun 09\nFestivo · 1 día — — — — —", "Lunes 09/03/2026\nHuelga (no remunerado) (08:45) — — 00:00h — 00:00h")
    month = upload(client, pdf(text)).json()
    assert (month["strikes"], month["holidays"]) == (1, 0)
    detail = client.get(f"/api/attendance/months/{month['id']}").json()
    assert next(d for d in detail["day_rows"] if d["day"] == "2026-03-09")["kind"] == "strike"
    assert client.post(f"/api/attendance/months/{month['id']}/validate", headers=H).status_code == 200
    assert calendar_days(client)["2026-03-09"] == ("absence", "sesame")
    named = {d["day"]: d["name"] for d in client.get("/api/calendar").json()["days_off"]}
    assert named["2026-03-09"] == "Huelga"   # al pasar el ratón por el día se sabe qué fue


def test_a_strike_keeps_the_name_the_user_already_gave_to_that_day(client, pdf, sample_text):
    add_day_off(client, "2026-03-09", "absence", name="Mi nombre")
    text = sample_text.replace("Lun 09\nFestivo · 1 día — — — — —", "Lunes 09/03/2026\nHuelga (no remunerado) (08:45) — — 00:00h — 00:00h")
    month = upload(client, pdf(text)).json()
    client.post(f"/api/attendance/months/{month['id']}/validate", headers=H)
    named = {d["day"]: d["name"] for d in client.get("/api/calendar").json()["days_off"]}
    assert named["2026-03-09"] == "Mi nombre"


def test_validate_without_a_body_takes_the_pdf_side(client, pdf, sample_text):
    add_day_off(client, "2026-03-09", "vacation")
    month_id = upload(client, pdf(sample_text)).json()["id"]
    assert client.post(f"/api/attendance/months/{month_id}/validate", headers=H).status_code == 200
    assert calendar_days(client)["2026-03-09"] == ("holiday", "sesame")


def test_a_day_the_pdf_no_longer_has_is_removed_when_it_came_from_the_provider(client, pdf, sample_text):
    add_day_off(client, "2026-03-02", "vacation", origin="sesame")   # el PDF dice que trabajó ese día
    month_id = upload(client, pdf(sample_text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    assert "2026-03-02" not in calendar_days(client)


def test_edit_a_day_of_a_draft(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    url = f"/api/attendance/months/{month_id}/days/2026-03-03"
    detail = client.patch(url, json={"kind": "none", "worked": 525, "theoretical": 525, "telework": 100, "onsite": 425}, headers=H).json()
    day = next(d for d in detail["day_rows"] if d["day"] == "2026-03-03")
    assert (day["worked"], day["telework"], day["onsite"], day["possible_telework"], day["edited"]) == (525, 100, 425, 0, True)
    assert detail["worked"] == 1445 - 530 + 525
    off = client.patch(url, json={"kind": "vacation"}, headers=H).json()
    assert next(d for d in off["day_rows"] if d["day"] == "2026-03-03")["worked"] == 0


def test_edit_rejects_a_split_larger_than_the_day_and_an_unknown_day(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    url = f"/api/attendance/months/{month_id}/days/2026-03-03"
    assert client.patch(url, json={"kind": "none", "worked": 100, "theoretical": 525, "telework": 80, "onsite": 80}, headers=H).status_code == 422
    assert client.patch(f"/api/attendance/months/{month_id}/days/2026-03-01", json={"kind": "none"}, headers=H).status_code == 404


def test_reuploading_a_validated_month_shows_what_changed(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    newer = sample_text.replace("08:00 \\(CET\\)", "09:00 \\(CET\\)") if "\\(CET\\)" in sample_text else sample_text.replace("08:00", "09:00")
    newer = newer.replace("Generado automáticamente el 10/03/2026", "Generado automáticamente el 11/03/2026")
    draft = upload(client, pdf(newer)).json()
    assert draft["status"] == "draft" and draft["replaces_validated"]
    assert client.get(f"/api/attendance/months/{draft['id']}").json()["changes"] == []   # mismo contenido por día


def test_worked_time_is_compared_with_jira_hours_per_day_and_week(client, pdf, sample_text):
    from datetime import date

    from app.database.session import SessionLocal
    from app.models import Worklog
    with SessionLocal() as db:
        db.add(Worklog(id="1", issue_key="ABC-1", day=date(2026, 3, 2), seconds=8 * 3600))
        db.add(Worklog(id="2", issue_key="ABC-1", day=date(2026, 3, 3), seconds=3600))
        db.commit()
    detail = client.get(f"/api/attendance/months/{upload(client, pdf(sample_text)).json()['id']}").json()
    assert {d["day"]: d["jira"] for d in detail["day_rows"]}["2026-03-02"] == 480
    assert detail["jira_total"] == 540
    assert detail["weeks"][1]["start"] == "2026-03-02" and detail["weeks"][1]["jira"] == 540


def test_missing_months_are_reported_once_something_is_loaded(client, pdf, sample_text, monkeypatch):
    from datetime import date

    from app.utils import dates
    monkeypatch.setattr(dates, "today", lambda: date(2026, 4, 10))
    assert client.get("/api/attendance/missing").json() == []
    upload(client, pdf(sample_text))
    assert client.get("/api/attendance/missing").json() == ["2026-01", "2026-02", "2026-04"]


def validate_sample(client, pdf, text):
    month_id = upload(client, pdf(text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    return month_id


def test_unknown_labels_are_listed_and_classified_once(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text.replace("Teletrabajo", "Guardia"))).json()["id"]
    labels = client.get("/api/attendance/labels").json()
    assert labels["unknown"] == [{"label": "Guardia", "segments": 1}] and labels["known"] == []
    assert client.get(f"/api/attendance/months/{month_id}").json()["telework"] == 0
    after = client.put("/api/attendance/labels", json={"label": "  guardia ", "classification": "telework"}, headers=H).json()
    assert after["unknown"] == [] and after["known"] == [{"label": "guardia", "classification": "telework"}]
    detail = client.get(f"/api/attendance/months/{month_id}").json()
    assert detail["telework"] == 195
    assert [s["classification"] for d in detail["day_rows"] for s in d["segments"]] == ["onsite", "telework"]


def test_a_classified_label_is_remembered_in_later_imports(client, pdf, sample_text):
    client.put("/api/attendance/labels", json={"label": "Guardia", "classification": "onsite"}, headers=H)
    month = upload(client, pdf(sample_text.replace("Teletrabajo", "Guardia"))).json()
    assert (month["telework"], month["onsite"]) == (0, 330 + 390 + 195)
    assert client.get("/api/attendance/labels").json()["unknown"] == []


def test_classifying_does_not_touch_days_edited_by_hand(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text.replace("Teletrabajo", "Guardia"))).json()["id"]
    client.patch(f"/api/attendance/months/{month_id}/days/2026-03-02", json={"kind": "none", "worked": 525, "theoretical": 525, "telework": 0, "onsite": 525}, headers=H)
    client.put("/api/attendance/labels", json={"label": "Guardia", "classification": "telework"}, headers=H)
    day = next(d for d in client.get(f"/api/attendance/months/{month_id}").json()["day_rows"] if d["day"] == "2026-03-02")
    assert (day["telework"], day["onsite"]) == (0, 525)


def test_the_label_classification_must_be_telework_or_onsite(client):
    assert client.put("/api/attendance/labels", json={"label": "X", "classification": "unknown"}, headers=H).status_code == 422


def test_a_validated_month_can_be_edited_and_the_calendar_follows_that_day(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    assert calendar_days(client)["2026-03-04"] == ("vacation", "sesame")
    url = lambda day: f"/api/attendance/months/{month_id}/days/{day}"  # noqa: E731
    detail = client.patch(url("2026-03-04"), json={"kind": "none", "worked": 525, "theoretical": 525, "telework": 0, "onsite": 525}, headers=H).json()
    assert detail["status"] == "validated" and detail["worked"] == 1445 + 525
    assert "2026-03-04" not in calendar_days(client)
    client.patch(url("2026-03-03"), json={"kind": "holiday"}, headers=H)
    assert calendar_days(client)["2026-03-03"] == ("holiday", "sesame")


def test_editing_a_validated_day_leaves_a_manual_day_off_alone(client, pdf, sample_text):
    add_day_off(client, "2026-03-03", "absence")
    month_id = upload(client, pdf(sample_text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)   # el PDF dice que trabajó: se queda lo manual
    client.patch(f"/api/attendance/months/{month_id}/days/2026-03-03", json={"kind": "none", "worked": 500, "theoretical": 525}, headers=H)
    assert calendar_days(client)["2026-03-03"] == ("absence", "manual")


def test_possible_telework_is_flagged_on_the_month_and_resolved_per_day(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    assert month["pending_days"] == 1 and month["possible_telework"] == 530
    url = f"/api/attendance/months/{month['id']}/resolve"
    detail = client.post(url, json={"choice": "telework", "day": "2026-03-03"}, headers=H).json()
    day = next(d for d in detail["day_rows"] if d["day"] == "2026-03-03")
    assert (day["telework"], day["possible_telework"], day["edited"]) == (530, 0, True)
    assert (detail["pending_days"], detail["telework"], detail["possible_telework"]) == (0, 195 + 530, 0)
    assert client.post(url, json={"choice": "onsite", "day": "2026-03-03"}, headers=H).status_code == 404


def test_resolving_the_whole_month_as_onsite(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    detail = client.post(f"/api/attendance/months/{month_id}/resolve", json={"choice": "onsite"}, headers=H).json()
    assert (detail["pending_days"], detail["onsite"], detail["telework"]) == (0, 330 + 390 + 530, 195)
    assert client.post(f"/api/attendance/months/{month_id}/resolve", json={"choice": "onsite"}, headers=H).status_code == 200   # sin nada pendiente no falla
    assert client.post(f"/api/attendance/months/{month_id}/resolve", json={"choice": "other"}, headers=H).status_code == 422


def test_resolving_a_validated_month_changes_the_telework_figures(client, pdf, sample_text, monkeypatch):
    from datetime import date

    from app.utils import dates
    monkeypatch.setattr(dates, "today", lambda: date(2026, 3, 11))
    month_id = validate_sample(client, pdf, sample_text)
    assert client.get("/api/telework").json()["pending_days"] == 1
    client.post(f"/api/attendance/months/{month_id}/resolve", json={"choice": "onsite", "day": "2026-03-03"}, headers=H)
    state = client.get("/api/telework").json()
    assert (state["pending_days"], state["telework"], state["possible_telework"]) == (0, 195, 0)


def test_a_single_clock_in_can_be_reclassified_and_the_day_split_follows(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    days = client.get(f"/api/attendance/months/{month_id}").json()["day_rows"]
    day = next(d for d in days if d["day"] == "2026-03-02")
    segment = next(s for s in day["segments"] if s["classification"] == "telework")
    url = f"/api/attendance/months/{month_id}/segments/{segment['id']}"
    detail = client.patch(url, json={"classification": "onsite"}, headers=H).json()
    changed = next(d for d in detail["day_rows"] if d["day"] == "2026-03-02")
    assert changed["edited"] and changed["telework"] == day["telework"] - segment["minutes"]
    assert changed["onsite"] == day["onsite"] + segment["minutes"]
    assert client.patch(url, json={"classification": "unknown"}, headers=H).status_code == 422
    assert client.patch(f"/api/attendance/months/{month_id}/segments/999999", json={"classification": "onsite"}, headers=H).status_code == 404


def test_a_clock_in_can_change_its_hours_and_the_day_and_month_follow(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    detail = client.get(f"/api/attendance/months/{month['id']}").json()
    day = next(d for d in detail["day_rows"] if d["day"] == "2026-03-02")
    morning = day["segments"][0]
    url = f"/api/attendance/months/{month['id']}/segments/{morning['id']}"
    changed = client.patch(url, json={"start": "07:00", "end": "13:00"}, headers=H).json()
    row = next(d for d in changed["day_rows"] if d["day"] == "2026-03-02")
    assert (row["first_in"], row["segments"][0]["minutes"], row["onsite"]) == ("07:00", 360, 360)
    assert row["worked"] == day["worked"] + 30 and changed["worked"] == month["worked"] + 30
    assert client.patch(url, json={"start": "13:00", "end": "07:00"}, headers=H).status_code == 422
    assert client.patch(url, json={"start": "07:00"}, headers=H).status_code == 422
    assert client.patch(url, json={}, headers=H).status_code == 422


def test_the_split_of_a_day_without_clock_ins_keeps_what_is_still_pending(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    body = {"kind": "none", "worked": 530, "theoretical": 525, "telework": 0, "onsite": 200, "possible": 330}
    detail = client.patch(f"/api/attendance/months/{month_id}/days/2026-03-03", json=body, headers=H).json()
    day = next(d for d in detail["day_rows"] if d["day"] == "2026-03-03")
    assert (day["onsite"], day["possible_telework"], day["edited"]) == (200, 330, True)
    assert client.patch(f"/api/attendance/months/{month_id}/days/2026-03-03", json={**body, "possible": 400}, headers=H).status_code == 422


def test_a_day_is_saved_in_one_go_with_its_changed_clock_ins(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    day = next(d for d in client.get(f"/api/attendance/months/{month['id']}").json()["day_rows"] if d["day"] == "2026-03-02")
    morning, afternoon = day["segments"]
    body = {"kind": "none", "worked": day["worked"], "theoretical": 500, "telework": 0, "onsite": 0,
            "segments": [{"id": morning["id"], "start": "08:00", "end": "13:00"}, {"id": afternoon["id"], "classification": "onsite"}]}
    detail = client.patch(f"/api/attendance/months/{month['id']}/days/2026-03-02", json=body, headers=H).json()
    saved = next(d for d in detail["day_rows"] if d["day"] == "2026-03-02")
    assert (saved["first_in"], saved["theoretical"], saved["edited"]) == ("08:00", 500, True)
    assert (saved["onsite"], saved["telework"]) == (300 + 195, 0) and saved["worked"] == day["worked"] - 30
    missing = {**body, "segments": [{"id": 999999, "minutes": 10}]}
    assert client.patch(f"/api/attendance/months/{month['id']}/days/2026-03-02", json=missing, headers=H).status_code == 404


def test_a_pdf_without_year_is_imported_once_the_year_is_given(client, pdf, sample_text):
    data = pdf(sample_text.replace(" de 2026", "").replace("/2026", ""))
    refused = upload(client, data)
    assert refused.status_code == 422 and refused.json()["code"] == "year_required"
    ok = client.post("/api/attendance/import?provider=sesame&year=2025", content=data, headers=RAW)
    assert ok.status_code == 200 and ok.json()["month"] == "2025-03"
    assert client.post("/api/attendance/import?provider=sesame&year=1800", content=data, headers=RAW).status_code == 422


def test_a_closed_open_day_no_longer_adds_its_theoretical_time_twice(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    assert not month["balance_reliable"] and month["accumulated_adjusted"] == 70 + 525
    url = f"/api/attendance/months/{month['id']}/days/2026-03-10"
    done = client.patch(url, json={"kind": "none", "worked": 525, "theoretical": 525, "telework": 0, "onsite": 525}, headers=H).json()
    assert done["open_days"] == 0 and done["balance_reliable"]
    assert done["accumulated"] == 70 + 525 and done["accumulated_adjusted"] == 70 + 525   # antes salía 525 de más


def test_a_day_that_stays_open_keeps_counting_its_theoretical_time(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    url = f"/api/attendance/months/{month['id']}/days/2026-03-10"
    still = client.patch(url, json={"kind": "none", "worked": 0, "theoretical": 480}, headers=H).json()
    assert still["open_days"] == 1 and not still["balance_reliable"]
    assert still["accumulated_adjusted"] == still["accumulated"] + 480


def test_an_open_day_turned_into_a_day_off_stops_counting_as_missing(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    off = client.patch(f"/api/attendance/months/{month['id']}/days/2026-03-10", json={"kind": "holiday"}, headers=H).json()
    assert off["open_days"] == 0 and off["balance_reliable"]
    assert off["accumulated_adjusted"] == off["accumulated"] == 70 + 525


def test_an_oversized_pdf_is_rejected_by_the_header_and_while_streaming(client, monkeypatch):
    monkeypatch.setattr("app.controllers.dependencies.ATTENDANCE_MAX_BYTES", 1000)
    assert upload(client, b"%PDF" + b"0" * 2000).status_code == 413
    chunked = client.post("/api/attendance/import", content=iter([b"0" * 600, b"0" * 600]), headers=RAW)
    assert chunked.status_code == 413


def day_off_of(client, day):
    return next(d for d in client.get("/api/calendar").json()["days_off"] if d["day"] == day)


def test_editing_a_validated_day_keeps_the_origin_and_name_of_a_manual_day_off(client, pdf, sample_text):
    add_day_off(client, "2026-03-03", "absence", name="Local fiesta")
    month_id = upload(client, pdf(sample_text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)    # el PDF dice que trabajó: se queda lo manual
    client.patch(f"/api/attendance/months/{month_id}/days/2026-03-03", json={"kind": "holiday"}, headers=H)
    entry = day_off_of(client, "2026-03-03")
    assert (entry["kind"], entry["origin"], entry["name"]) == ("holiday", "manual", "Local fiesta")   # cambia el tipo, nada más
    client.patch(f"/api/attendance/months/{month_id}/days/2026-03-03", json={"kind": "none", "worked": 500, "theoretical": 525}, headers=H)
    assert day_off_of(client, "2026-03-03")["origin"] == "manual"   # y volver a trabajar tampoco lo borra


def test_editing_a_validated_day_still_takes_over_what_came_from_the_provider(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    assert calendar_days(client)["2026-03-04"] == ("vacation", "sesame")
    client.patch(f"/api/attendance/months/{month_id}/days/2026-03-04", json={"kind": "holiday"}, headers=H)
    assert calendar_days(client)["2026-03-04"] == ("holiday", "sesame")


def test_a_day_with_hours_but_no_mode_or_clock_ins_is_flagged_without_changing_the_split(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    assert month["unclassified_days"] == 0
    detail = client.patch(f"/api/attendance/months/{month['id']}/days/2026-03-03", json={"kind": "none", "worked": 500, "theoretical": 525}, headers=H).json()
    day = next(d for d in detail["day_rows"] if d["day"] == "2026-03-03")
    assert day["unclassified"] and day["onsite"] == day["telework"] == day["possible_telework"] == 0
    assert (detail["unclassified_days"], detail["pending_days"]) == (1, 0)
    assert (detail["telework"], detail["onsite"]) == (195, 330 + 390)   # el reparto del mes no se mueve
    fixed = client.patch(f"/api/attendance/months/{month['id']}/days/2026-03-03", json={"kind": "none", "worked": 500, "theoretical": 525, "telework": 500}, headers=H).json()
    assert fixed["unclassified_days"] == 0


def test_reclassifying_a_label_leaves_the_segments_of_an_edited_day_alone(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    day = "2026-03-02"
    client.patch(f"/api/attendance/months/{month_id}/days/{day}", json={"kind": "none", "worked": 525, "theoretical": 525, "telework": 100, "onsite": 425}, headers=H)
    before = day_of(client, month_id, day)
    client.put("/api/attendance/labels", json={"label": "Trabajo - Normal", "classification": "telework"}, headers=H)
    after = day_of(client, month_id, day)
    assert (after["telework"], after["onsite"], after["segments"]) == (before["telework"], before["onsite"], before["segments"])


def test_an_older_pdf_than_the_validated_month_is_flagged(client, pdf, sample_text):
    month_id = upload(client, pdf(sample_text)).json()["id"]
    client.post(f"/api/attendance/months/{month_id}/validate", headers=H)
    newer = upload(client, pdf(sample_text)).json()
    assert newer["replaces_validated"] and not newer["older_than_validated"]   # misma generación: no es anterior
    client.delete(f"/api/attendance/months/{newer['id']}", headers=H)
    older = upload(client, pdf(sample_text.replace("10/03/2026 a las 08:00", "01/03/2026 a las 08:00"))).json()
    assert older["replaces_validated"] and older["older_than_validated"]


def day_of(client, month_id, day):
    return next(d for d in client.get(f"/api/attendance/months/{month_id}").json()["day_rows"] if d["day"] == day)


def test_a_day_edit_that_does_not_send_the_theoretical_time_keeps_it(client, pdf, sample_text):
    month = upload(client, pdf(sample_text)).json()
    segment = day_of(client, month["id"], "2026-03-02")["segments"][0]
    detail = client.patch(f"/api/attendance/months/{month['id']}/days/2026-03-02",
                          json={"kind": "none", "segments": [{"id": segment["id"], "classification": "telework"}]}, headers=H).json()
    assert next(d for d in detail["day_rows"] if d["day"] == "2026-03-02")["theoretical"] == 525
    assert detail["theoretical"] == month["theoretical"] and detail["balance"] == month["balance"]
