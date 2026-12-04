"""Lectura mínima de calendarios ICS para importar vacaciones y ausencias (eventos de día completo)."""
import re
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException

ALLOWED_HOSTS = ("outlook.office365.com", "outlook.office.com", "outlook.live.com", "calendar.google.com")
MAX_BYTES = 5_000_000


def check_url(url: str) -> str:
    url = re.sub(r"^webcal://", "https://", url.strip())
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise HTTPException(422, "Solo se admiten enlaces https publicados desde Outlook o Google Calendar.")
    return url


def download(url: str) -> str:
    try:
        response = httpx.get(check_url(url), timeout=30)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(502, "No se ha podido descargar el calendario.") from exc
    if len(response.content) > MAX_BYTES:
        raise HTTPException(413, "El calendario es demasiado grande.")
    return response.text


def _day(value: str) -> date:
    return datetime.strptime(value[:8], "%Y%m%d").date()


def days_off(text: str, keywords: list[str]) -> dict[date, tuple[str, str]]:
    """Devuelve {día: (tipo, título)} de los eventos de día completo cuyo título contiene una palabra clave."""
    if "BEGIN:VCALENDAR" not in text:
        raise HTTPException(422, "El contenido no es un calendario ICS.")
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
