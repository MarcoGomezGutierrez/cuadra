"""Lectura mínima de calendarios ICS para importar vacaciones y ausencias (eventos de día completo)."""
import re
from datetime import date, datetime, timedelta
from urllib.parse import urlparse, urlunparse

import httpx

from app.constants.validation import ICS_MAX_BYTES
from app.exceptions import AppError
from app.utils.i18n import tr

ALLOWED_HOSTS = ("outlook.office365.com", "outlook.office.com", "outlook.live.com", "calendar.google.com")


def check_url(url: str) -> str:
    """La dirección que se va a descargar, reconstruida: el servidor sale de la lista y nunca del texto escrito."""
    url = re.sub(r"^webcal://", "https://", url.strip())
    refused = AppError(422, tr("Solo se admiten enlaces https publicados desde Outlook o Google Calendar.", "Only https links published from Outlook or Google Calendar are accepted."))
    try:
        parsed = urlparse(url)
        port = parsed.port
    except ValueError as exc:
        raise refused from exc
    host = next((allowed for allowed in ALLOWED_HOSTS if allowed == parsed.hostname), None)
    if parsed.scheme != "https" or host is None or parsed.username or parsed.password or port not in (None, 443):
        raise refused
    return urlunparse(("https", host, parsed.path, "", parsed.query, ""))


def download(url: str) -> str:
    try:
        response = httpx.get(check_url(url), timeout=30, follow_redirects=False)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise AppError(502, tr("No se ha podido descargar el calendario.", "The calendar could not be downloaded.")) from exc
    if len(response.content) > ICS_MAX_BYTES:
        raise AppError(413, tr("El calendario es demasiado grande.", "The calendar is too large."))
    return response.text


def _day(value: str) -> date:
    return datetime.strptime(value[:8], "%Y%m%d").date()


def days_off(text: str, keywords: list[str]) -> dict[date, tuple[str, str]]:
    """Devuelve {día: (tipo, título)} de los eventos de día completo cuyo título contiene una palabra clave."""
    if "BEGIN:VCALENDAR" not in text:
        raise AppError(422, tr("El contenido no es un calendario ICS.", "The content is not an ICS calendar."))
    lines = re.sub(r"\r?\n[ \t]", "", text).splitlines()
    result: dict[date, tuple[str, str]] = {}
    event: dict[str, tuple[str, str]] | None = None
    for line in lines:
        if line == "BEGIN:VEVENT":
            event = {}
        elif line == "END:VEVENT" and event is not None:
            title = event.get("SUMMARY", ("", ""))[1].replace("\\,", ",")
            params, start = event.get("DTSTART", ("", ""))
            low = title.lower()
            all_day = len(start) == 8 or "VALUE=DATE" in params.split(";")
            if start and all_day and any(k.lower() in low for k in keywords if k):
                first = _day(start)
                end = event.get("DTEND", ("", ""))[1]
                last = _day(end) - timedelta(days=1) if end else first
                kind = "holiday" if "festivo" in low else "vacation" if "vacacion" in low else "absence"
                for offset in range(min((last - first).days, 366) + 1):
                    result[first + timedelta(days=offset)] = (kind, title[:120])
            event = None
        elif event is not None and ":" in line:
            name, value = line.split(":", 1)
            key, _, params = name.partition(";")
            event[key] = (params, value)
    return result
