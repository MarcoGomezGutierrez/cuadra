import json

import pytest

from app.exceptions import AppError
from app.services import transfer_format as fmt
from app.utils import crypto

SETTINGS = [
    {"key": "jira", "value": {"base_url": "https://x", "email": "a@b", "token": "", "account_id": "1"}},
    {"key": "calendar", "value": {"url": "", "keywords": ["festivo"]}},
    {"key": "sesame_check", "value": {"threshold_minutes": 6, "clockwork_url": "https://clock/me", "adjustments": {}}},
]


def tables():
    rows = json.loads(json.dumps(SETTINGS))
    rows[0]["value"]["token"] = crypto.encrypt("jira-token")
    rows[1]["value"]["url"] = crypto.encrypt("https://outlook.office365.com/x.ics")
    return {"settings": rows, "projects": []}


def built(password="una-clave-larga"):
    return fmt.build(tables(), 3, "2.2.1", "2026-12-22T10:00:00", password)


def test_the_secrets_never_travel_in_the_clear():
    text = json.dumps(built())
    for secret in ("jira-token", "outlook.office365.com", "https://clock/me"):
        assert secret not in text
    assert all(not row["value"].get(field) for row in built()["tables"]["settings"] for field in ("token", "url", "clockwork_url"))


def test_the_secrets_come_back_with_the_password_and_are_encrypted_again_for_this_computer():
    data = fmt.parse(json.dumps(built()), 3)
    secrets = fmt.open_secrets(data, "una-clave-larga")
    assert secrets == {"jira.token": "jira-token", "calendar.url": "https://outlook.office365.com/x.ics", "sesame_check.clockwork_url": "https://clock/me"}
    restored = {row["key"]: row["value"] for row in fmt.restore_secrets(data["tables"]["settings"], secrets)}
    assert crypto.decrypt(restored["jira"]["token"]) == "jira-token" and crypto.decrypt(restored["calendar"]["url"]).endswith("x.ics")
    assert restored["sesame_check"]["clockwork_url"] == "https://clock/me"


def test_a_wrong_password_is_refused_and_no_password_means_no_secrets():
    data = fmt.parse(json.dumps(built()), 3)
    with pytest.raises(AppError) as error:
        fmt.open_secrets(data, "otra-distinta")
    assert error.value.status_code == 400
    assert fmt.open_secrets(data, "") == {}


def test_without_a_password_the_file_carries_no_secrets_at_all():
    assert built(password="")["secrets"] is None


@pytest.mark.parametrize("content", ["", "not json", "[]", '{"format": "other"}', '{"format": "cuadra-export", "version": 1, "schema": 1, "tables": []}',
                                     '{"format": "cuadra-export", "version": 1, "schema": 1, "tables": {"settings": [1]}}'])
def test_something_that_is_not_an_export_is_refused(content):
    with pytest.raises(AppError) as error:
        fmt.parse(content, 3)
    assert error.value.status_code == 422


def test_a_file_from_a_newer_version_is_refused_and_an_older_one_is_accepted():
    newer_schema = {**built(), "schema": 4}
    newer_format = {**built(), "version": 2}
    for data in (newer_schema, newer_format):
        with pytest.raises(AppError) as error:
            fmt.parse(json.dumps(data), 3)
        assert "más nueva" in error.value.message or "newer" in error.value.message
    assert fmt.parse(json.dumps({**built(), "schema": 1}), 3)["schema"] == 1
