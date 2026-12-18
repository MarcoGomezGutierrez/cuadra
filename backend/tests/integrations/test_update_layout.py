import pytest

from app.integrations.update import layout


def test_target_path_is_version_slash_bundle():
    assert layout.target_path("v2.2.0", "cuadra-linux-x64.tar.gz") == "2.2.0/cuadra-linux-x64.tar.gz"


def test_a_path_cannot_be_built_from_something_that_is_not_a_version():
    with pytest.raises(ValueError):
        layout.target_path("../etc", "x")


def test_latest_json_round_trips():
    assert layout.parse_latest(layout.latest_content("v2.2.0")) == "2.2.0"


def test_a_prerelease_is_only_latest_where_the_channel_allows_it():
    raw = layout.latest_content("2.2.0-rc1")
    with pytest.raises(ValueError):
        layout.parse_latest(raw)
    assert layout.parse_latest(raw, allow_prerelease=True) == "2.2.0-rc1"


@pytest.mark.parametrize("raw", [b"[]", b'{"version": 2}', b'{"nothing": 1}', b"not json", b'{"version": "../x"}'])
def test_a_malformed_latest_json_is_refused(raw):
    with pytest.raises(ValueError):
        layout.parse_latest(raw)
