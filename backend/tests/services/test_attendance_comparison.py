from datetime import date

from app.services import attendance_comparison as c


def d(day):
    return date(2026, 3, day)


def test_rows_only_cover_days_where_something_is_said():
    rows = c.calendar_rows([(d(2), "none"), (d(3), "vacation"), (d(4), "holiday"), (d(5), "company_day")],
                           {d(2): ("absence", "manual"), d(4): ("holiday", "manual"), d(6): ("holiday", "manual")}, "sesame")
    by_day = {r.day: r for r in rows}
    assert sorted(by_day) == [d(2), d(3), d(4), d(5)]    # el día 6 no está en el PDF
    assert (by_day[d(3)].state, by_day[d(3)].default) == ("imported_only", "imported")
    assert (by_day[d(4)].state, by_day[d(4)].default) == ("same", "imported")          # se vincula
    assert (by_day[d(2)].state, by_day[d(2)].default) == ("manual_only", "manual")     # se respeta lo puesto a mano
    assert by_day[d(5)].imported == "compensation"


def test_different_kinds_default_to_the_pdf():
    row = c.calendar_rows([(d(3), "vacation")], {d(3): ("holiday", "manual")}, "sesame")[0]
    assert (row.state, row.default, row.manual) == ("different", "imported", "holiday")


def test_a_day_imported_before_that_the_pdf_no_longer_has_is_removed():
    row = c.calendar_rows([(d(3), "none")], {d(3): ("vacation", "sesame")}, "sesame")[0]
    assert (row.state, row.default) == ("manual_only", "imported")


def test_plan_follows_the_defaults_and_the_choices():
    rows = c.calendar_rows([(d(2), "none"), (d(3), "vacation"), (d(4), "holiday"), (d(5), "vacation")],
                           {d(2): ("absence", "manual"), d(4): ("holiday", "manual"), d(5): ("holiday", "manual")}, "sesame")
    plan = c.plan_calendar(rows, {})
    assert sorted(plan.upserts) == [(d(3), "vacation"), (d(4), "holiday"), (d(5), "vacation")] and plan.deletes == []
    chosen = c.plan_calendar(rows, {d(2): "imported", d(5): "manual"})
    assert sorted(chosen.upserts) == [(d(3), "vacation"), (d(4), "holiday")] and chosen.deletes == [d(2)]


def test_changes_between_two_versions_of_a_month():
    before = {d(2): ("none", 525, 525), d(3): ("none", 400, 525), d(4): ("vacation", 0, 0)}
    after = {d(2): ("none", 525, 525), d(3): ("none", 530, 525), d(5): ("holiday", 0, 0)}
    changes = c.day_changes(before, after)
    assert [x["day"] for x in changes] == [d(3), d(4), d(5)]
    assert changes[0]["before"]["worked"] == 400 and changes[0]["after"]["worked"] == 530
    assert changes[1]["after"] is None and changes[2]["before"] is None


def test_weeks_run_from_monday_to_sunday():
    weeks = c.weekly([(d(1), 0, 0, 30), (d(2), 500, 525, 480), (d(8), 0, 0, 60), (d(9), 100, 525, 90)])
    assert [(w["start"], w["worked"], w["jira"]) for w in weeks] == [(date(2026, 2, 23), 0, 30), (d(2), 500, 540), (d(9), 100, 90)]


def test_missing_months_of_the_current_year_once_something_is_loaded():
    assert c.missing_months(date(2026, 4, 10), set()) == []
    assert c.missing_months(date(2026, 4, 10), {"2026-03"}) == ["2026-01", "2026-02", "2026-04"]
    assert c.missing_months(date(2026, 4, 10), {"2025-12", "2026-01", "2026-02", "2026-03", "2026-04"}) == []
