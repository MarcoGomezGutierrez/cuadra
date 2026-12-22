import httpx
import pytest

from app.exceptions import AppError
from app.integrations import ics_client


@pytest.mark.parametrize("url, expected", [
    ("https://outlook.office365.com/owa/calendar/x/y/calendar.ics", "https://outlook.office365.com/owa/calendar/x/y/calendar.ics"),
    ("webcal://outlook.office365.com/owa/calendar/x/calendar.ics", "https://outlook.office365.com/owa/calendar/x/calendar.ics"),
    ("  https://calendar.google.com/calendar/ical/a%40b.com/private-k/basic.ics ", "https://calendar.google.com/calendar/ical/a%40b.com/private-k/basic.ics"),
    ("https://outlook.live.com:443/owa/calendar/x.ics?a=1#frag", "https://outlook.live.com/owa/calendar/x.ics?a=1"),
])
def test_an_accepted_link_is_rebuilt_from_the_allowed_host(url, expected):
    assert ics_client.check_url(url) == expected


@pytest.mark.parametrize("url", [
    "http://outlook.office365.com/x.ics",
    "https://evil.example.com/x.ics",
    "https://outlook.office365.com.evil.example.com/x.ics",
    "https://outlook.office365.com@evil.example.com/x.ics",
    "https://evil.example.com@outlook.office365.com/x.ics",
    "https://outlook.office365.com:8443/x.ics",
    "https://outlook.office365.com:notaport/x.ics",
    "file:///etc/passwd",
    "",
])
def test_a_link_to_any_other_place_is_refused(url):
    with pytest.raises(AppError) as error:
        ics_client.check_url(url)
    assert error.value.status_code == 422


def test_a_redirect_is_never_followed(monkeypatch):
    seen = {}

    def fake_get(url, **kwargs):
        seen.update(kwargs)
        return httpx.Response(302, headers={"location": "http://169.254.169.254/"}, request=httpx.Request("GET", url))

    monkeypatch.setattr(ics_client.httpx, "get", fake_get)
    with pytest.raises(AppError):
        ics_client.download("https://outlook.office365.com/x.ics")
    assert seen["follow_redirects"] is False
