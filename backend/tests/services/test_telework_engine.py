from datetime import date

from app.services import telework_engine as te
from app.services.engine import Calendar

CAL = Calendar((525, 525, 525, 525, 390))
TH = te.Thresholds()
ONE_MONTH = te.Phase(date(2026, 1, 1), None, 30, 1)


def days(*rows):
    return [te.WorkedDay(date(2026, 3, d), worked, tele, possible) for d, worked, tele, possible in rows]


def test_the_active_phase_is_the_one_covering_the_day_or_the_default():
    phases = [te.Phase(date(2026, 1, 1), date(2026, 3, 31), 30, 3), te.Phase(date(2026, 4, 1), None, 40, 6)]
    assert te.active_phase(phases, date(2026, 2, 10)).percent == 30
    assert te.active_phase(phases, date(2026, 9, 1)).window_months == 6
    default = te.active_phase(phases, date(2025, 6, 1))
    assert (default.percent, default.window_months) == (te.DEFAULT_PERCENT, te.DEFAULT_WINDOW_MONTHS)


def test_the_window_is_centred_on_today():
    start, end = te.window(date(2026, 3, 16), 3)
    assert (date(2026, 3, 16) - start) == (end - date(2026, 3, 16)) and (end - start).days == 92
    assert te.window(date(2026, 3, 16), 1) == (date(2026, 3, 1), date(2026, 3, 31))


def test_status_margins_and_the_far_below_warning_only_for_high_targets():
    assert te.status(30, 30, TH) == ("ok", False)
    assert te.status(34.9, 30, TH) == ("warn", False)
    assert te.status(35.1, 30, TH) == ("over", False)
    assert te.status(10, 30, TH) == ("ok", False)        # un objetivo bajo no avisa por quedarse por debajo
    assert te.status(40, 60, TH) == ("ok", True)
    assert te.status(50, 60, TH) == ("ok", False)


def test_limit_remaining_allowance_and_todays_split():
    # ventana 1-31 de marzo, hoy lunes 16: hasta ayer se trabajaron 2100 min, 525 de teletrabajo y 525 de posible
    result = te.evaluate(date(2026, 3, 16), ONE_MONTH, days((2, 525, 525, 0), (3, 525, 0, 525), (4, 525, 0, 0), (5, 525, 0, 0)), CAL, TH)
    assert (result["worked"], result["telework"], result["possible_telework"]) == (2100, 525, 525)
    assert result["remaining"] == 6030 and result["total"] == 8130
    assert (result["limit"], result["used"], result["left"]) == (2439, 1050, 1389)
    assert (result["percent_confirmed"], result["percent_used"], result["status"]) == (25.0, 50.0, "over")
    assert result["today"] == {"minutes": 525, "telework": 121, "onsite": 404, "margin": False}
    assert not result["exceeded"]


def test_when_the_limit_is_exceeded_today_is_all_onsite():
    result = te.evaluate(date(2026, 3, 16), ONE_MONTH, days(*[(d, 525, 525, 0) for d in (2, 3, 4, 5, 9, 10, 11, 12, 13)]), CAL, TH)
    assert result["exceeded"] and result["left"] < 0
    assert result["today"]["telework"] == 0 and result["today"]["onsite"] == 525


def test_with_plenty_of_margin_today_can_be_all_telework():
    result = te.evaluate(date(2026, 3, 30), te.Phase(date(2026, 1, 1), None, 90, 1), days((16, 525, 0, 0), (17, 525, 0, 0)), CAL, TH)
    assert result["today"]["margin"] and result["today"]["telework"] == 525


def test_weekends_and_days_off_do_not_count_as_remaining_time():
    cal = Calendar((525, 525, 525, 525, 390), days_off={date(2026, 3, 17): 1.0})
    assert te.evaluate(date(2026, 3, 16), ONE_MONTH, [], cal, TH)["remaining"] == 6030 - 525
    saturday = te.evaluate(date(2026, 3, 14), ONE_MONTH, [], CAL, TH)
    assert saturday["today"]["minutes"] == 0 and saturday["today"]["telework"] == 0


def test_months_between():
    assert te.months_between(date(2025, 11, 20), date(2026, 2, 3)) == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_a_range_is_summarised_in_total_and_per_bucket_against_the_target():
    rows = days((2, 525, 100, 0), (3, 525, 0, 200), (10, 525, 525, 0))
    month = te.summarize(date(2026, 3, 1), date(2026, 3, 31), rows, ONE_MONTH, TH)
    assert month["unit"] == "day" and len(month["buckets"]) == 31
    assert (month["worked"], month["telework"], month["possible_telework"], month["onsite"]) == (1575, 625, 200, 750)
    assert (month["percent_confirmed"], month["percent_used"], month["days"], month["telework_days"]) == (39.7, 52.4, 3, 3)
    assert month["status"] == "over"  # 52,4 % frente a un objetivo del 30 %
    assert sum(b["worked"] for b in month["buckets"]) == month["worked"]


def test_long_ranges_are_grouped_by_week_and_then_by_month():
    week = te.summarize(date(2026, 1, 1), date(2026, 3, 31), days((2, 525, 0, 0)), ONE_MONTH, TH)
    assert week["unit"] == "week" and week["buckets"][0]["start"] == date(2026, 1, 1) and week["buckets"][1]["start"] == date(2026, 1, 5)
    assert week["buckets"][-1]["end"] == date(2026, 3, 31)
    year = te.summarize(date(2026, 1, 1), date(2026, 12, 31), days((2, 525, 0, 0)), ONE_MONTH, TH)
    assert year["unit"] == "month" and [b["start"].month for b in year["buckets"]] == list(range(1, 13))


def test_a_range_without_work_has_zero_percentages():
    empty = te.summarize(date(2026, 3, 1), date(2026, 3, 7), [], ONE_MONTH, TH)
    assert (empty["worked"], empty["percent_used"], empty["status"]) == (0, 0.0, "ok")
