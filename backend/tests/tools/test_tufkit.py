"""El módulo común de metadatos que usan la herramienta del propietario y la del CI."""
from datetime import timedelta

import pytest
import tufkit


def test_a_private_key_survives_the_round_trip_through_text():
    signer = tufkit.new_signer()
    text = tufkit.signer_to_text(signer)
    assert tufkit.key_id(tufkit.signer_from_text(text)) == tufkit.key_id(signer)


def test_a_key_is_one_line_with_a_recognisable_prefix():
    text = tufkit.signer_to_text(tufkit.new_signer())
    assert text.startswith("cuadra-key-1:") and "\n" not in text and len(text) < 80


def test_a_key_pasted_back_from_a_password_manager_still_works():
    """Los gestores y las terminales añaden espacios y saltos de línea: la clave debe leerse igual."""
    signer = tufkit.new_signer()
    text = tufkit.signer_to_text(signer)
    for mangled in (" " + text + " ", text + "\r\n", text[:20] + "\n" + text[20:], "\t".join(text[i:i + 10] for i in range(0, len(text), 10))):
        assert tufkit.key_id(tufkit.signer_from_text(mangled)) == tufkit.key_id(signer)


@pytest.mark.parametrize("bad", ["", "hello", "cuadra-key-1:", "cuadra-key-1:AAAA", "cuadra-key-2:" + "A" * 43, "-----BEGIN PRIVATE KEY-----"])
def test_text_that_is_not_a_key_is_refused(bad):
    with pytest.raises(ValueError):
        tufkit.signer_from_text(bad)


def test_check_signs_accepts_only_the_key_the_root_lists():
    root_key, other = tufkit.new_signer(), tufkit.new_signer()
    assert tufkit.check_signs(root_key, tufkit.key_id(root_key))
    assert not tufkit.check_signs(other, tufkit.key_id(root_key))


def test_a_new_root_is_signed_by_its_root_key_and_lists_the_ci_key(update_repo):
    root = update_repo.root.signed
    assert root.version == 1 and tufkit.generation(update_repo.root) == 1
    assert root.roles["root"].keyids == [tufkit.key_id(update_repo.root_key)]
    assert root.roles["targets"].keyids == [tufkit.key_id(update_repo.ci_key)]
    assert tufkit.key_id(update_repo.root_key) in update_repo.root.signatures


def test_next_root_keeps_the_key_line_and_signs_with_the_previous_root_key(update_repo):
    new_ci = tufkit.new_signer()
    root = tufkit.next_root(update_repo.root, update_repo.root_key, new_ci)
    assert root.signed.version == 2 and tufkit.generation(root) == tufkit.generation(update_repo.root)
    assert list(root.signatures) == [tufkit.key_id(update_repo.root_key)]
    assert root.signed.roles["timestamp"].keyids == [tufkit.key_id(new_ci)]


def test_the_expiries_are_those_of_the_design_unless_overridden(update_repo):
    now = tufkit.now_utc()
    status = tufkit.status(update_repo.dir, now)
    assert {role: round(info["days_left"]) for role, info in status.items()} == tufkit.DAYS
    tufkit.renew(update_repo.dir, update_repo.ci_key, now=now, days={"timestamp": 2})
    assert round(tufkit.status(update_repo.dir, now)["timestamp"]["days_left"]) == 2


def test_a_release_records_the_length_and_hash_of_each_bundle(update_repo):
    bundle = update_repo.release("v2.2.0", content=b"abc")
    targets = tufkit.load(update_repo.dir, "targets").signed.targets
    entry = targets["2.2.0/cuadra-linux-x64.tar.gz"]
    assert entry.length == 3 and entry.hashes["sha256"] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert bundle.read_bytes() == b"abc"
    latest = (update_repo.dir / "targets" / f"{targets['latest.json'].hashes['sha256']}.latest.json").read_text()
    assert latest == '{"version": "2.2.0"}'


def test_only_the_newest_versions_are_kept(update_repo):
    for version in ("2.1.0", "2.2.0", "2.3.0", "2.4.0", "2.4.1-rc1"):
        update_repo.release(version)
    kept = {name.split("/")[0] for name in tufkit.load(update_repo.dir, "targets").signed.targets if name != "latest.json"}
    assert kept == {"2.3.0", "2.4.0", "2.4.1-rc1"}


def test_renewing_changes_versions_and_expiries_but_not_the_releases(update_repo):
    update_repo.release("2.2.0")
    before = {role: info["version"] for role, info in tufkit.status(update_repo.dir).items()}
    targets_before = dict(tufkit.load(update_repo.dir, "targets").signed.targets)
    tufkit.renew(update_repo.dir, update_repo.ci_key, now=tufkit.now_utc() + timedelta(days=5))
    after = {role: info["version"] for role, info in tufkit.status(update_repo.dir).items()}
    assert all(after[role] == before[role] + 1 for role in ("targets", "snapshot", "timestamp")) and after["root"] == before["root"]
    assert tufkit.load(update_repo.dir, "targets").signed.targets == targets_before


def test_old_metadata_files_are_pruned_but_every_root_is_kept(update_repo):
    for _ in range(6):
        tufkit.renew(update_repo.dir, update_repo.ci_key)
    names = sorted(p.name for p in update_repo.dir.iterdir() if p.is_file())
    assert sum(n.endswith(".targets.json") for n in names) == tufkit.KEEP_VERSIONS
    assert sum(n.endswith(".snapshot.json") for n in names) == tufkit.KEEP_VERSIONS
    assert "1.root.json" in names
    new_root = tufkit.next_root(update_repo.root, update_repo.root_key, update_repo.ci_key)
    tufkit.publish_root(update_repo.dir, new_root, update_repo.ci_key)
    assert {"1.root.json", "2.root.json"} <= {p.name for p in update_repo.dir.iterdir()}


def test_only_the_current_and_the_previous_latest_file_are_kept_and_the_current_one_is_never_lost(update_repo):
    for version in ("2.1.0", "2.2.0", "2.3.0", "2.4.0"):
        update_repo.release(version)
    files = {p.name.split(".")[0] for p in (update_repo.dir / "targets").glob("*.latest.json")}
    current = tufkit.load(update_repo.dir, "targets").signed.targets["latest.json"].hashes["sha256"]
    assert len(files) == 2 and current in files
    tufkit.renew(update_repo.dir, update_repo.ci_key)
    assert {p.name.split(".")[0] for p in (update_repo.dir / "targets").glob("*.latest.json")} == {current}
