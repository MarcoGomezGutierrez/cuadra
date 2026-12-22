from app.repository import transfer_repository
from app.services import transfer_engine as engine


def project(pid, name, **extra):
    return {"id": pid, "name": name, "color": "#0f6fff", "active": True, **extra}


FILE = {
    "settings": [{"key": "workday", "value": {"week_template": [1]}}, {"key": "planning", "value": {"under_pct": 5}}],
    "projects": [project(7, "Alfa"), project(8, "Beta")],
    "sources": [{"id": 1, "project_id": 7, "kind": "board", "value": "10"}, {"id": 2, "project_id": 8, "kind": "board", "value": "20"}],
    "phases": [{"id": 1, "project_id": 7, "start_date": "2026-01-01", "end_date": None, "percent": 50.0}],
    "days_off": [{"id": 1, "day": "2026-01-01", "kind": "holiday", "name": "", "fraction": 1.0, "origin": "manual"},
                 {"id": 2, "day": "2026-01-02", "kind": "vacation", "name": "", "fraction": 1.0, "origin": "manual"}],
    "attendance_months": [{"id": 3, "provider": "sesame", "month": "2026-03", "status": "validated"}],
    "attendance_days": [{"id": 4, "month_id": 3, "day": "2026-03-02"}],
    "attendance_segments": [{"id": 5, "day_id": 4, "label": "Normal"}],
    "worklogs": [{"id": "w1", "issue_key": "A-1", "project_id": 7}, {"id": "w2", "issue_key": "B-1", "project_id": 8}],
    "sync_log": [{"id": 1, "at": "2026-03-01T10:00:00", "ok": True, "message": "ok"}],
}


def test_every_table_of_the_database_is_exported_and_imported():
    """Si se añade una tabla nueva y no se tiene en cuenta aquí, esta prueba avisa."""
    assert set(engine.HANDLED) == set(transfer_repository.NAMES)


def test_on_an_empty_base_everything_is_added_with_its_references_following_the_new_ids():
    plan = engine.plan(FILE, {}, copy_log=True)
    assert {name: len(rows) for name, rows in plan.rows.items() if rows} == {
        "settings": 2, "projects": 2, "sources": 2, "phases": 1, "days_off": 2, "attendance_months": 1, "attendance_days": 1,
        "attendance_segments": 1, "worklogs": 2, "sync_log": 1}
    assert [p["id"] for p in plan.rows["projects"]] == [1, 2]
    assert [(s["project_id"], s["value"]) for s in plan.rows["sources"]] == [(1, "10"), (2, "20")]
    assert plan.rows["phases"][0]["project_id"] == 1
    assert plan.rows["attendance_days"][0]["month_id"] == 1 and plan.rows["attendance_segments"][0]["day_id"] == 1
    assert {w["id"]: w["project_id"] for w in plan.rows["worklogs"]} == {"w1": 1, "w2": 2}


def test_merging_keeps_what_exists_and_adds_only_what_is_new():
    current = {"settings": [{"key": "workday", "value": {"week_template": [9]}}],
               "projects": [project(1, "Alfa")], "sources": [{"id": 1, "project_id": 1, "kind": "board", "value": "10"}],
               "days_off": [{"id": 1, "day": "2026-01-01", "kind": "absence", "name": "x", "fraction": 1.0, "origin": "manual"}],
               "worklogs": [{"id": "w1", "issue_key": "A-1", "project_id": 1}]}
    plan = engine.plan(FILE, current, copy_log=False)
    assert [r["key"] for r in plan.rows["settings"]] == ["planning"] and plan.skipped["settings"] == 1     # no pisa los ajustes actuales
    assert [p["name"] for p in plan.rows["projects"]] == ["Beta"] and plan.rows["projects"][0]["id"] == 2
    assert plan.rows["phases"] == [] and plan.skipped["phases"] == 1          # Alfa ya existe: se queda con sus fases
    assert [s["project_id"] for s in plan.rows["sources"]] == [2]
    assert [d["day"] for d in plan.rows["days_off"]] == ["2026-01-02"]
    assert [w["id"] for w in plan.rows["worklogs"]] == ["w2"] and plan.rows["worklogs"][0]["project_id"] == 2
    assert plan.rows["sync_log"] == []                                         # el registro de lecturas no se fusiona


def test_hours_of_a_project_that_already_exists_follow_the_local_project():
    current = {"projects": [project(4, "Beta")]}
    plan = engine.plan(FILE, current, copy_log=False)
    assert {w["id"]: w["project_id"] for w in plan.rows["worklogs"]} == {"w1": 5, "w2": 4}


def test_a_source_already_used_by_another_project_is_not_duplicated():
    current = {"projects": [project(1, "Otro")], "sources": [{"id": 1, "project_id": 1, "kind": "board", "value": "20"}]}
    plan = engine.plan(FILE, current, copy_log=False)
    assert [s["value"] for s in plan.rows["sources"]] == ["10"] and plan.skipped["sources"] == 1


def test_a_month_that_already_exists_is_kept_with_its_days():
    current = {"attendance_months": [{"id": 9, "provider": "sesame", "month": "2026-03", "status": "validated"}]}
    plan = engine.plan(FILE, current, copy_log=False)
    assert plan.rows["attendance_months"] == [] and plan.rows["attendance_days"] == [] and plan.rows["attendance_segments"] == []
    assert plan.skipped["attendance_days"] == 1


def test_a_file_from_an_older_version_without_some_tables_is_fine():
    plan = engine.plan({"settings": FILE["settings"]}, {}, copy_log=True)
    assert len(plan.rows["settings"]) == 2 and plan.rows["projects"] == []
