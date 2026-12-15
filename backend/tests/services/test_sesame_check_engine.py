from datetime import date

from app.services import sesame_check_engine as sc

D = lambda day: date(2026, 3, day)  # noqa: E731


def test_the_difference_is_jira_minus_sesame_per_month_with_a_running_balance():
    sesame = {D(2): 525, D(3): 525, date(2026, 4, 1): 525}
    jira = {D(2): 525, D(3): 465, date(2026, 4, 1): 600}
    r = sc.compare(sesame, jira, {}, 6)
    assert [(m["month"], m["sesame"], m["jira"], m["difference"], m["balance"]) for m in r["months"]] == [
        ("2026-03", 1050, 990, -60, -60), ("2026-04", 525, 600, 75, 15)]
    assert (r["sesame"], r["jira"], r["balance"]) == (1575, 1590, 15)


def test_only_differences_above_the_threshold_are_mismatches_newest_first():
    sesame = {D(2): 525, D(3): 525, D(4): 525, D(5): 0}
    jira = {D(2): 519, D(3): 518, D(4): 600, D(5): 30}   # 6 min no cuenta, 7 sí; Jira de más también cuenta
    r = sc.compare(sesame, jira, {}, 6)
    assert [(m["date"], m["difference"]) for m in r["mismatches"]] == [(D(5), 30), (D(4), 75), (D(3), -7)]
    assert sc.compare(sesame, jira, {}, 60)["mismatches"][0]["date"] == D(4)


def test_adjustments_are_independent_per_month_and_move_the_balance():
    r = sc.compare({D(2): 525}, {D(2): 465}, {"2026-03": {"minutes": 60, "note": "pausa"}}, 6)
    month = r["months"][0]
    assert (month["difference"], month["adjustment"], month["note"], month["balance"]) == (-60, 60, "pausa", 0)
    assert r["adjustment"] == 60 and r["balance"] == 0
