from datetime import date, datetime, time

import pytest

from app.exceptions import AppError
from app.integrations.attendance import importer_for
from app.integrations.attendance.sesame_pdf import SesamePdf, extract_text, minutes
from app.utils import i18n


def parse(text):
    return SesamePdf().parse_text(text)


def test_minutes_understands_signs_and_long_hours():
    assert (minutes("08:45h"), minutes("+00:23h"), minutes("-06:46h"), minutes("174:45h")) == (525, 23, -406, 10485)


def test_parses_the_month_header_and_totals(sample_text):
    month = parse(sample_text)
    assert (month.provider, month.month) == ("sesame", "2026-03")
    assert (month.period_start, month.period_end) == (date(2026, 3, 1), date(2026, 3, 10))
    assert (month.theoretical, month.worked, month.balance) == (1965, 1445, -520)
    assert month.accumulated == 70 and month.accumulated_since == date(2026, 1, 1)
    assert month.generated_at == datetime(2026, 3, 10, 8, 0)


def test_parses_days_segments_ranges_and_the_open_day(sample_text):
    days = {d.day.day: d for d in parse(sample_text).days}
    assert sorted(days) == [2, 3, 4, 5, 6, 9, 10]          # los fines de semana no se guardan
    monday = days[2]
    assert (monday.worked, monday.theoretical, monday.first_in, monday.last_out) == (525, 525, time(7, 30), time(16, 35))
    assert [(s.label, s.minutes, s.mode) for s in monday.segments] == [("Normal", 330, "onsite"), ("Teletrabajo", 195, "web")]
    assert (days[3].mode, days[3].worked, days[3].segments) == ("web", 530, [])
    assert [(days[n].kind, days[n].worked) for n in (4, 5, 9)] == [("vacation", 0), ("vacation", 0), ("holiday", 0)]
    assert days[10].open and days[10].theoretical == 525 and days[10].last_out is None
    assert not days[2].open


def test_a_text_that_is_not_a_sesame_summary_is_invalid():
    with pytest.raises(AppError) as error:
        parse("Factura 123\nTotal 50 EUR")
    assert error.value.status_code == 422 and "no es un PDF válido de Sesame" in error.value.message


def test_a_period_of_more_than_one_month_is_refused(sample_text):
    with pytest.raises(AppError, match="más de un mes"):
        parse(sample_text.replace("al 10 de marzo de 2026", "al 10 de abril de 2026"))


@pytest.mark.parametrize("old, new", [
    ("Martes 10/03/2026 07:30 / —", "Martes 10/03/2026 07:30 a —"),          # una fila de día que no se entiende
    ("Vacaciones · 2 días", "Baja médica · 2 días"),                          # un tipo de día desconocido
    ("Tiempo trabajado\n24:05h", "Tiempo trabajado\n24:05"),                  # la cabecera cambió
    ("TOTAL DEL PERIODO 24:05h", "TOTAL 24:05h"),                             # falta el total
    ("Saldo acumulado\n+01:10hDel año, desde el 01/01/2026", "Saldo acumulado\n+01:10h"),
    ("Lunes 02/03/2026", "Lunes 31/02/2026"),                                  # un día que no existe
    ("Del 1 de marzo de 2026 al 10 de marzo de 2026", "Del 31 de febrero de 2026 al 10 de marzo de 2026"),
    ("Vacaciones · 2 días — — —", "Vacaciones · 2 días — — —\nMié 04 – Jue 05"),   # un rango que acaba el documento sin su tipo
])
def test_a_changed_layout_asks_for_a_fix_instead_of_guessing(sample_text, old, new):
    assert old in sample_text
    with pytest.raises(AppError) as error:
        parse(sample_text.replace(old, new))
    assert error.value.status_code == 422
    assert "formato ha cambiado" in error.value.message and "incidencia en GitHub" in error.value.message


def test_totals_that_do_not_add_up_are_refused(sample_text):
    with pytest.raises(AppError, match="no suman"):
        parse(sample_text.replace("Tiempo teórico\n32:45h", "Tiempo teórico\n40:00h"))
    with pytest.raises(AppError, match="no suman"):
        parse(sample_text.replace("Tiempo trabajado\n24:05h", "Tiempo trabajado\n30:00h"))


def test_the_rounding_of_a_minute_per_day_is_tolerated(sample_text):
    month = parse(sample_text.replace("Tiempo trabajado\n24:05h", "Tiempo trabajado\n24:07h"))  # 2 min de diferencia, 3 días con horas
    assert month.worked == 1447


def test_messages_follow_the_language_of_the_request(sample_text):
    i18n.use("en")
    try:
        with pytest.raises(AppError, match="not a valid Sesame PDF"):
            parse("hola")
        with pytest.raises(AppError, match="layout has changed"):
            parse(sample_text.replace("Vacaciones · 2 días", "Baja médica · 2 días"))
    finally:
        i18n.use("es")


def test_reads_a_real_pdf_file(sample_text, pdf):
    data = pdf(sample_text)
    assert "Resumen de tiempo trabajado" in extract_text(data)[0]
    importer = importer_for("sesame")
    assert importer.detect(data) and not importer.detect(pdf("Otra cosa"))
    month = importer.parse(data)
    assert month.month == "2026-03" and len(month.days) == 7


def test_garbage_bytes_are_not_a_valid_pdf():
    with pytest.raises(AppError, match="no es un PDF válido"):
        SesamePdf().parse(b"esto no es un pdf")


def test_unknown_provider():
    with pytest.raises(AppError, match="desconocido"):
        importer_for("otro")


def without_years(text):
    return text.replace(" de 2026", "").replace("/2026", "")


def test_a_pdf_that_says_the_year_in_no_place_asks_for_it(sample_text):
    with pytest.raises(AppError) as error:
        SesamePdf().parse_text(without_years(sample_text))
    assert error.value.status_code == 422 and error.value.code == "year_required"


def test_the_year_given_by_the_user_completes_a_pdf_without_year(sample_text):
    month = SesamePdf().parse_text(without_years(sample_text), year=2025)
    assert month.month == "2025-03" and month.period_start == date(2025, 3, 1) and month.days[0].day.year == 2025
    assert month.accumulated_since == date(2025, 1, 1)


def test_the_year_is_found_in_the_document_before_asking(sample_text):
    only_period = without_years(sample_text).replace("Del 1 de marzo al 10 de marzo", "Del 1 de marzo de 2024 al 10 de marzo de 2024")
    assert SesamePdf().parse_text(only_period).month == "2024-03"
    only_days = without_years(sample_text).replace("Lunes 02/03", "Lunes 02/03/2024")
    assert SesamePdf().parse_text(only_days).month == "2024-03"


def test_the_year_can_come_from_the_title_of_the_pdf(sample_text):
    assert SesamePdf().parse_text(without_years(sample_text), title="Resumen de tiempo trabajado - marzo 2023").month == "2023-03"
    assert SesamePdf().parse_text(sample_text, year=1999).month == "2026-03"  # lo que dice el PDF manda sobre lo que se indique



def test_a_pdf_with_too_many_pages_or_too_much_text_is_rejected(monkeypatch, pdf, sample_text):
    from app.integrations.attendance import sesame_pdf

    data = pdf(sample_text)
    assert extract_text(data)[0]
    monkeypatch.setattr(sesame_pdf, "MAX_PDF_PAGES", 0)
    with pytest.raises(AppError) as pages:
        extract_text(data)
    assert pages.value.status_code == 422
    monkeypatch.setattr(sesame_pdf, "MAX_PDF_PAGES", 40)
    monkeypatch.setattr(sesame_pdf, "MAX_PDF_TEXT_CHARS", 50)
    with pytest.raises(AppError) as text:
        extract_text(data)
    assert text.value.status_code == 422


def test_a_pdf_that_runs_out_of_memory_is_rejected_instead_of_crashing(monkeypatch, pdf, sample_text):
    from app.integrations.attendance import sesame_pdf

    def exhausted(*_):
        raise MemoryError

    monkeypatch.setattr(sesame_pdf, "PdfReader", exhausted)
    with pytest.raises(AppError) as error:
        extract_text(pdf(sample_text))
    assert error.value.status_code == 422


def test_the_year_of_the_accumulated_balance_is_the_last_resort(sample_text):
    text = without_years(sample_text).replace("Del 1 de marzo al 10 de marzo", "Del 1 de marzo al 10 de marzo")
    text = text.replace("desde el 01/01", "desde el 01/12/2025").replace("Lunes 02/03", "Lunes 02/03/2026")
    month = SesamePdf().parse_text(text)
    assert month.month == "2026-03" and month.accumulated_since == date(2025, 12, 1)


def test_a_range_that_ends_the_document_without_its_type_is_refused(sample_text):
    from app.integrations.attendance.sesame_pdf import RANGE_START, read_days
    lines = [line.strip() for line in sample_text.splitlines()]
    cut = next(i for i, line in enumerate(lines) if RANGE_START.match(line))
    with pytest.raises(AppError, match="sin su tipo"):
        read_days(lines[: cut + 1], date(2026, 3, 1))


WITH_PAUSE = """Lunes 02/03/2026 07:30 / 16:35 30 min 08:45h 08:45h 00:00h
Trabajo - Normal 07:30 / 13:00 — 05:30h Biométrico
Descanso - Comida (no remunerado) 13:00 / 13:30 30 min — Web
Trabajo - Teletrabajo 13:30 / 16:35 — 03:05h Web"""


def test_a_break_in_minutes_and_its_rest_rows_do_not_count_as_work(sample_text):
    text = sample_text.replace("""Lunes 02/03/2026 07:30 / 16:35 — 08:45h 08:45h 00:00h
Trabajo - Normal 07:30 / 13:00 — 05:30h Biométrico
Trabajo - Teletrabajo 13:20 / 16:35 — 03:15h Web""", WITH_PAUSE)
    monday = next(d for d in parse(text).days if d.day.day == 2)
    assert (monday.worked, monday.theoretical, monday.kind) == (525, 525, "none")
    assert [(s.label, s.minutes) for s in monday.segments] == [("Normal", 330), ("Teletrabajo", 185)]   # la pausa no es un tramo


def test_a_break_in_hours_is_still_understood(sample_text):
    assert parse(sample_text.replace("Lunes 02/03/2026 07:30 / 16:35 — 08:45h", "Lunes 02/03/2026 07:30 / 16:35 00:30h 08:45h"))


def test_a_strike_day_is_a_day_without_worked_or_theoretical_time(sample_text):
    text = sample_text.replace("Lun 09\nFestivo · 1 día — — — — —", "Lunes 09/03/2026\nHuelga (no remunerado) (08:45) — — 00:00h — 00:00h")
    strike = next(d for d in parse(text).days if d.day.day == 9)
    assert (strike.kind, strike.worked, strike.theoretical, strike.segments) == ("strike", 0, 0, [])


@pytest.mark.parametrize("line", ["Baja médica (no remunerado) (08:45) — — 00:00h — 00:00h", "Martes 10/03/2026 07:30"])
def test_a_day_line_followed_by_something_unknown_asks_for_a_fix(sample_text, line):
    with pytest.raises(AppError, match="formato ha cambiado"):
        parse(sample_text.replace("Lun 09\nFestivo · 1 día — — — — —", "Lunes 09/03/2026\n" + line))


def test_a_day_line_at_the_end_without_its_type_asks_for_a_fix(sample_text):
    with pytest.raises(AppError, match="formato ha cambiado"):
        parse(sample_text.replace("Martes 10/03/2026 07:30 / — — 00:00h 08:45h -08:45h Biométrico\n", "Martes 10/03/2026\n"))
