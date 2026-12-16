from datetime import date

import pytest

from app.integrations.attendance import ParsedDay, ParsedSegment
from app.services.attendance_engine import classify_segment, day_minutes


@pytest.mark.parametrize("label, mode, expected", [
    ("Teletrabajo", "web", "telework"),
    ("TELETRABAJO", "onsite", "telework"),            # el tipo manda sobre el modo
    ("Normal", "web", "onsite"),
    ("Trabajo remoto", "web", "telework"),
    ("Home Office", "web", "telework"),
    ("Teléwork", "web", "telework"),                  # sin tildes ni mayúsculas
    ("Telecosa", "web", "unknown"),                   # no está en el diccionario
    ("Presencial en oficina remota", "web", "telework"),   # si dijera ambas cosas, gana teletrabajo
    ("Teletrabajos", "web", "unknown"),               # palabras completas, no trozos
    ("Visita cliente", "web", "unknown"),
    ("", "onsite", "onsite"),                         # sin tipo, el modo presencial es presencial
    ("", "web", "unknown"),
    ("  ", None, "unknown"),
])
def test_classify_segment(label, mode, expected):
    assert classify_segment(label, mode) == expected


def seg(label, minutes, mode):
    return ParsedSegment(label, None, None, minutes, mode)


def test_day_with_segments_adds_each_class():
    day = ParsedDay(date(2026, 3, 2), "none", worked=525, segments=[seg("Normal", 330, "onsite"), seg("Teletrabajo", 195, "web")])
    classes = [classify_segment(s.label, s.mode) for s in day.segments]
    result = day_minutes(day, classes)
    assert (result.onsite, result.telework, result.possible_telework) == (330, 195, 0)


def test_web_day_without_segments_is_possible_telework():
    day = ParsedDay(date(2026, 3, 3), "none", worked=530, mode="web")
    result = day_minutes(day, [])
    assert (result.onsite, result.telework, result.possible_telework) == (0, 0, 530)


def test_onsite_day_without_segments_is_onsite():
    day = ParsedDay(date(2026, 3, 6), "none", worked=390, mode="onsite")
    assert day_minutes(day, []).onsite == 390


def test_a_web_segment_without_type_is_possible_telework_and_an_unknown_type_counts_nowhere():
    day = ParsedDay(date(2026, 3, 4), "none", worked=300, segments=[seg("", 100, "web"), seg("Visita cliente", 200, "web")])
    classes = [classify_segment(s.label, s.mode) for s in day.segments]
    result = day_minutes(day, classes)
    assert (result.onsite, result.telework, result.possible_telework) == (0, 0, 100)


def test_holidays_and_vacations_have_no_minutes():
    assert day_minutes(ParsedDay(date(2026, 3, 9), "holiday"), []).onsite == 0
