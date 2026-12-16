from datetime import date, timedelta

from app.services.engine import (
    Calendar,
    PhaseSpan,
    ProjectData,
    debt_before,
    recommend_week,
    status_for,
    target,
    today_plan,
)

CAL = Calendar((525, 525, 525, 525, 390))
WEEK = date(2026, 11, 9)  # lunes


def project(pid, percent, logged=None, start=date(2026, 11, 2), end=None):
    return ProjectData(pid, [PhaseSpan(start, end, percent)], logged or {})


def test_week_capacity_and_special_hours():
    assert CAL.capacity_between(WEEK, WEEK + timedelta(days=6)) == 2490  # 41h 30m
    summer = Calendar(CAL.week_template, ((date(2026, 7, 1), date(2026, 8, 31), 420),))
    assert summer.capacity_between(date(2026, 7, 6), date(2026, 7, 12)) == 2100  # viernes también 7h


def test_days_off_reduce_capacity():
    cal = Calendar(CAL.week_template, days_off={WEEK: 1.0, WEEK + timedelta(days=1): 0.5})
    assert cal.capacity_between(WEEK, WEEK + timedelta(days=6)) == 2490 - 525 - 262.5


def test_percent_change_keeps_past():
    p = ProjectData(1, [PhaseSpan(date(2026, 11, 2), date(2026, 11, 8), 60), PhaseSpan(WEEK, None, 40)], {})
    assert target(p, CAL, date(2026, 11, 2), date(2026, 11, 8)) == 2490 * 0.6
    assert target(p, CAL, WEEK, WEEK + timedelta(days=6)) == 2490 * 0.4
    assert debt_before(p, CAL, WEEK) == 2490 * 0.6


def test_colors():
    assert status_for(100, 90, 90, 20) == "over"
    assert status_for(90, 100, 100, 20) == "ok"
    assert status_for(50, 100, 100, 20) == "under"
    assert status_for(0, 0, 0, 20) == "none"


def test_recommendation_rebalances_without_extra_hours():
    day = date(2026, 11, 2)
    a = project(1, 60, {day: 2490 * 0.7})
    b = project(2, 40, {day: 2490 * 0.3})
    ra, rb = recommend_week([a, b], CAL, WEEK, max_shift_pct=25, max_extra=0)
    assert round(ra.recommended + rb.recommended) == 2490
    assert round(ra.recommended) == round(2490 * 0.5)
    assert round(rb.recommended) == round(2490 * 0.5)
    assert ra.outlook == rb.outlook == "this_week"


def test_large_gap_is_spread_until_end():
    day = date(2026, 11, 2)
    end = date(2026, 12, 18)
    a = project(1, 50, {day: 4000}, end=end)
    b = project(2, 50, {}, end=end)
    ra, rb = recommend_week([a, b], CAL, WEEK, max_shift_pct=15, max_extra=0)
    assert round(rb.recommended - rb.base) == round(2490 * 0.15)
    assert rb.outlook == "before_end"
    assert 0 < rb.needed_per_week < 2490 * 0.15


def test_unrecoverable_reports_residual():
    a = project(1, 100, {}, start=date(2026, 9, 7), end=date(2026, 11, 13))
    (r,) = recommend_week([a], CAL, WEEK, max_shift_pct=25, max_extra=300)
    assert r.recommended == r.base + 300
    assert r.outlook == "unrecoverable" and r.residual_at_end > 0


def test_finished_project_gets_nothing():
    a = project(1, 50, end=date(2026, 11, 6))
    (r,) = recommend_week([a], CAL, WEEK, 25, 0)
    assert r.recommended == 0


def test_today_plan_splits_remaining_week():
    a = project(1, 100, {WEEK: 525}, start=WEEK)
    recs = recommend_week([a], CAL, WEEK, 25, 0)
    plan = today_plan(recs, [a], CAL, WEEK + timedelta(days=1))
    assert round(plan[1]) == 525
    assert today_plan(recs, [a], CAL, WEEK + timedelta(days=5)) == {1: 0.0}
