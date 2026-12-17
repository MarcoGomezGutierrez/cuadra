"""La herramienta del CI: añade releases, renueva y avisa de las caducidades."""
from datetime import timedelta

import ci_tool
import pytest
import tufkit

from app.exceptions import AppError
from app.integrations.update import tuf_client

BUNDLE = "cuadra-linux-x64.tar.gz"


class FakeIssues(ci_tool.Issues):
    def __init__(self):
        self.created = []

    def exists(self, title):
        return any(t == title for t, _ in self.created)

    def create(self, title, body):
        self.created.append((title, body))


def run(*argv, key=None, issues=None):
    output = []
    code = ci_tool.main(list(argv), environment={ci_tool.KEY_VARIABLE: key} if key else {}, issues=issues, out=output.append)
    return code, "\n".join(output)


@pytest.fixture()
def bundle(tmp_path):
    path = tmp_path / BUNDLE
    path.write_bytes(b"the bundle")
    return path


def test_a_release_is_added_and_the_app_finds_it(update_repo, bundle):
    key = tufkit.signer_to_text(update_repo.ci_key)
    code, text = run("add-release", "--dir", str(update_repo.dir), "--version", "v2.2.0", str(bundle), key=key)
    assert code == 0 and "2.2.0" in text
    release = tuf_client.find_release(update_repo.url, update_repo.url + "/targets", update_repo.fresh_state(), update_repo.first_root, BUNDLE)
    assert (release.version, release.length) == ("2.2.0", len(b"the bundle"))


def test_a_prerelease_is_refused_unless_the_channel_allows_it(update_repo, bundle):
    key = tufkit.signer_to_text(update_repo.ci_key)
    code, text = run("add-release", "--dir", str(update_repo.dir), "--version", "v2.2.0-rc1", str(bundle), key=key)
    assert code == 1 and "prerelease" in text
    assert run("add-release", "--allow-prerelease", "--dir", str(update_repo.dir), "--version", "v2.2.0-rc1", str(bundle), key=key)[0] == 0


def test_latest_never_moves_backwards_but_a_repeated_run_is_fine(update_repo, bundle):
    key = tufkit.signer_to_text(update_repo.ci_key)
    base = ["add-release", "--dir", str(update_repo.dir)]
    assert run(*base, "--version", "2.3.0", str(bundle), key=key)[0] == 0
    code, text = run(*base, "--version", "2.2.0", str(bundle), key=key)
    assert code == 1 and "newer" in text
    assert run(*base, "--version", "2.3.0", str(bundle), key=key)[0] == 0   # volver a lanzar el mismo tag


def test_without_the_key_or_with_a_wrong_or_revoked_one_nothing_is_signed(update_repo, bundle):
    args = ("add-release", "--dir", str(update_repo.dir), "--version", "2.2.0", str(bundle))
    assert "not set" in run(*args)[1]
    assert "not a Cuadra key" in run(*args, key="garbage")[1]
    code, text = run(*args, key=tufkit.signer_to_text(tufkit.new_signer()))
    assert code == 1 and "rotated or revoked" in text
    assert tufkit.latest_version(update_repo.dir, "targets") == 1      # no se publicó nada


def test_a_missing_bundle_file_is_reported(update_repo, tmp_path):
    key = tufkit.signer_to_text(update_repo.ci_key)
    code, text = run("add-release", "--dir", str(update_repo.dir), "--version", "2.2.0", str(tmp_path / "nope.zip"), key=key)
    assert code == 1 and "nope.zip" in text


def test_renew_extends_the_short_expiries_with_the_ci_key_alone(update_repo):
    key = tufkit.signer_to_text(update_repo.ci_key)
    before = tufkit.status(update_repo.dir)["timestamp"]["expires"]
    assert run("renew", "--dir", str(update_repo.dir), "--days", "timestamp=20", key=key)[0] == 0
    after = tufkit.status(update_repo.dir)["timestamp"]
    assert after["expires"] > before and round(after["days_left"]) == 20
    assert run("renew", "--dir", str(update_repo.dir), key=None)[0] == 1


@pytest.mark.parametrize("days_left, expected", [(400, None), (61, None), (60, 60), (45, 60), (30, 30), (29.5, 30), (14, 14), (7, 7), (3, 7), (-2, 7)])
def test_the_threshold_a_root_is_within(days_left, expected):
    assert ci_tool.due_threshold(days_left) == expected


def make_root_expire_in(update_repo, days):
    tufkit.publish_root(update_repo.dir, tufkit.next_root(update_repo.root, update_repo.root_key, update_repo.ci_key, days=days), update_repo.ci_key)


def check(update_repo, issues, mention="owner", *channel):
    output = []
    code = ci_tool.main(["check-expiry", "--dir", str(update_repo.dir), "--repo", "o/r", "--mention", mention, *channel], issues=issues, out=output.append)
    return code, "\n".join(output)


def test_a_root_far_from_expiry_raises_no_warning(update_repo):
    issues = FakeIssues()
    assert check(update_repo, issues)[0] == 0 and issues.created == []


@pytest.mark.parametrize("days, threshold, code", [(50, 60, 0), (20, 30, 0), (10, 14, 0), (5, 7, 2)])
def test_an_issue_is_opened_once_per_threshold_and_it_fails_only_when_urgent(update_repo, days, threshold, code):
    make_root_expire_in(update_repo, days)
    issues = FakeIssues()
    assert check(update_repo, issues)[0] == code
    assert len(issues.created) == 1 and f"within {threshold} days" in issues.created[0][0]
    check(update_repo, issues)                                       # la semana siguiente: no se repite
    assert len(issues.created) == 1


def test_the_issue_mentions_the_owner_links_the_guide_and_gives_the_command(update_repo):
    make_root_expire_in(update_repo, 20)
    issues = FakeIssues()
    check(update_repo, issues, mention="the-owner")
    body = issues.created[0][1]
    assert body.startswith("@the-owner ") and "docs/key-rotation.md" in body and "owner_tool.py rotate" in body


def test_the_warning_says_which_channel_it_is_about_and_who_is_affected(update_repo):
    make_root_expire_in(update_repo, 20)
    prod, test = FakeIssues(), FakeIssues()
    check(update_repo, prod)
    check(update_repo, test, "owner", "--channel", "test")
    assert "(PRODUCTION channel)" in prod.created[0][0] and "real users receive" in prod.created[0][1] and "--channel test" not in prod.created[0][1]
    assert "(TEST channel)" in test.created[0][0] and "Real users are not affected" in test.created[0][1] and "owner_tool.py rotate --channel test" in test.created[0][1]
    assert prod.created[0][0] != test.created[0][0]            # un aviso de cada canal, aunque caduquen a la vez


def test_each_threshold_and_each_root_version_gets_its_own_issue(update_repo):
    issues = FakeIssues()
    make_root_expire_in(update_repo, 50)
    check(update_repo, issues)
    make_root_expire_in(update_repo, 20)        # raíz 3: otra versión, otro aviso
    check(update_repo, issues)
    assert len(issues.created) == 2 and len({title for title, _ in issues.created}) == 2


def test_an_expired_root_and_an_unrenewed_timestamp_are_reported_and_fail(update_repo):
    make_root_expire_in(update_repo, -1)
    issues = FakeIssues()
    assert check(update_repo, issues)[0] == 2 and "EXPIRED" in issues.created[0][0]
    tufkit.renew(update_repo.dir, update_repo.ci_key, now=tufkit.now_utc() - timedelta(days=30))   # no se renueva desde hace un mes
    issues = FakeIssues()
    assert check(update_repo, issues)[0] == 2
    assert any("not being renewed" in title for title, _ in issues.created)


def test_an_app_still_refuses_an_expired_root_the_warning_exists_to_prevent(update_repo):
    make_root_expire_in(update_repo, -1)
    with pytest.raises(AppError) as error:
        tuf_client.find_release(update_repo.url, update_repo.url + "/targets", update_repo.fresh_state(),
                                tufkit.root_bytes(update_repo.dir, 2), BUNDLE)
    assert error.value.code == "update_expired"
