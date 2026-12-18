import pytest

from app.utils import versions


def test_versions_sort_like_semver_with_prereleases():
    items = ["2.10.0", "2.2.0", "2.2.0-rc10", "2.2.0-rc2", "2.2.0-rc1", "v2.1.0", "2.2.0-beta"]
    assert sorted(items, key=versions.version_key) == ["v2.1.0", "2.2.0-beta", "2.2.0-rc1", "2.2.0-rc2", "2.2.0-rc10", "2.2.0", "2.10.0"]


@pytest.mark.parametrize("candidate, installed, expected", [
    ("2.2.0", "2.1.0", True),
    ("2.1.0", "2.1.0", False),
    ("2.0.9", "2.1.0", False),
    ("v2.2.0", "2.2.0", False),
    ("2.2.0", "2.2.0-rc3", True),
    ("2.2.0-rc3", "2.2.0", False),
    ("2.2.0-rc2", "2.2.0-rc1", True),
])
def test_only_a_strictly_newer_version_is_newer(candidate, installed, expected):
    assert versions.is_newer(candidate, installed) is expected


@pytest.mark.parametrize("bad", ["", "dev", "2.2", "2.2.0.1", "latest", "2.2.0-", "../2.2.0", "2.2.0/x"])
def test_anything_that_is_not_a_version_is_refused(bad):
    with pytest.raises(ValueError):
        versions.version_key(bad)


def test_prerelease_detection_and_normalize():
    assert versions.is_prerelease("2.2.0-rc1") and not versions.is_prerelease("2.2.0")
    assert versions.normalize(" v2.2.0 ") == "2.2.0"


@pytest.mark.parametrize("version, development", [(None, True), ("", True), ("dev", True), ("garbage", True), ("2.1.0", False), ("v2.1.0", False)])
def test_development_build_is_the_one_without_a_valid_version(version, development):
    assert versions.is_development(version) is development
