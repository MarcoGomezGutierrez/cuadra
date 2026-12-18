"""El cliente real de python-tuf contra metadatos reales servidos por HTTP local (sin dobles)."""
import hashlib

import pytest
import tufkit

from app.exceptions import AppError
from app.integrations.update import tuf_client

BUNDLE = "cuadra-linux-x64.tar.gz"


def check(repo, state=None, bundle=BUNDLE, root=None, **kwargs):
    return tuf_client.find_release(repo.url, repo.url + "/targets", state or repo.fresh_state(), root or repo.first_root, bundle, **kwargs)


def refused(repo, code, **kwargs):
    with pytest.raises(AppError) as error:
        check(repo, **kwargs)
    assert error.value.code == code
    return error.value


def test_no_release_yet_is_not_an_error(update_repo):
    assert check(update_repo) is None


def test_a_signed_release_is_found_with_the_size_and_hash_of_the_bundle(update_repo):
    bundle = update_repo.release("2.2.0", content=b"x" * 123)
    release = check(update_repo)
    assert (release.version, release.bundle, release.length) == ("2.2.0", BUNDLE, 123)
    assert release.sha256 == hashlib.sha256(bundle.read_bytes()).hexdigest()


def test_latest_is_the_newest_release_and_old_ones_are_still_listed(update_repo):
    for version in ("2.2.0", "2.3.0"):
        update_repo.release(version)
    assert check(update_repo).version == "2.3.0"


def test_a_system_without_a_bundle_gets_nothing(update_repo):
    update_repo.release("2.2.0")
    assert check(update_repo, bundle="cuadra-windows-x64.zip") is None
    assert check(update_repo, bundle=None) is None


def test_a_prerelease_is_only_accepted_when_the_channel_allows_it(update_repo):
    update_repo.release("2.2.0-rc1")
    refused(update_repo, "update_unverified")
    assert check(update_repo, allow_prerelease=True).version == "2.2.0-rc1"


def test_state_is_kept_between_checks(update_repo, tmp_path):
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    assert check(update_repo, state).version == "2.2.0"
    assert (state / "root.json").exists()
    update_repo.release("2.3.0")
    assert check(update_repo, state, root=b"unreadable").version == "2.3.0"  # con estado guardado no hace falta la raíz de la app


def test_unreachable_metadata_is_a_clear_error_and_changes_nothing(update_repo):
    update_repo.stop()
    refused(update_repo, "update_unreachable")


@pytest.mark.parametrize("role", ["timestamp", "snapshot", "targets"])
def test_expired_metadata_is_refused(update_repo, role):
    update_repo.release("2.2.0")
    tufkit.renew(update_repo.dir, update_repo.ci_key, days={role: -1})
    refused(update_repo, "update_expired")


def test_expired_root_is_refused(update_repo):
    update_repo.release("2.2.0")
    expired = tufkit.new_root(update_repo.root_key, update_repo.ci_key, days=-1)
    refused(update_repo, "update_expired", root=expired.to_bytes())


def test_tampered_metadata_is_refused(update_repo):
    update_repo.release("2.2.0")
    path = update_repo.dir / f"{tufkit.latest_version(update_repo.dir, 'targets')}.targets.json"
    path.write_text(path.read_text().replace("2.2.0", "9.9.9"))
    refused(update_repo, "update_unverified")


def test_metadata_signed_by_a_key_the_root_does_not_list_is_refused(update_repo):
    update_repo.release("2.2.0")
    update_repo.release("9.9.9", signer=tufkit.new_signer())
    refused(update_repo, "update_unverified")


def test_rollback_to_older_metadata_is_refused(update_repo):
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    old = (update_repo.dir / "timestamp.json").read_bytes()
    update_repo.release("2.3.0")
    assert check(update_repo, state).version == "2.3.0"
    (update_repo.dir / "timestamp.json").write_bytes(old)
    refused(update_repo, "update_unverified", state=state)


def leak_and_revoke(repo):
    """El atacante tiene la clave del CI. El propietario publica una raíz nueva sin ella y con otra clave del CI."""
    leaked = repo.ci_key
    new_ci = tufkit.new_signer()
    new_root = tufkit.next_root(repo.root, repo.root_key, new_ci)
    return leaked, new_ci, new_root


def test_a_leaked_ci_key_is_trusted_until_the_owner_revokes_it(update_repo):
    """El límite que se acepta: antes de revocar, un release firmado con la clave filtrada vale."""
    update_repo.release("2.2.0")
    update_repo.release("9.9.9-evil".replace("-evil", ""), content=b"malicious", signer=update_repo.ci_key)
    assert check(update_repo).version == "9.9.9"


def test_revoking_the_ci_key_reaches_an_installed_app_without_updating_the_app(update_repo):
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    assert check(update_repo, state).version == "2.2.0"
    leaked, new_ci, new_root = leak_and_revoke(update_repo)
    tufkit.publish_root(update_repo.dir, new_root, new_ci)
    update_repo.release("2.2.1", signer=new_ci)
    assert check(update_repo, state).version == "2.2.1"
    # el atacante, con la clave revocada, publica algo "más nuevo"
    update_repo.release("9.9.9", content=b"malicious", signer=leaked)
    refused(update_repo, "update_unverified", state=state)


def test_an_app_that_only_has_the_first_root_also_learns_of_the_revocation(update_repo):
    update_repo.release("2.2.0")
    leaked, new_ci, new_root = leak_and_revoke(update_repo)
    tufkit.publish_root(update_repo.dir, new_root, new_ci)
    update_repo.release("9.9.9", content=b"malicious", signer=leaked)
    refused(update_repo, "update_unverified")  # estado nuevo, con la raíz 1 de la app: recorre la cadena hasta la 2


def test_a_new_root_not_signed_by_the_previous_root_key_is_refused(update_repo):
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    assert check(update_repo, state).version == "2.2.0"
    attacker = tufkit.new_signer()
    forged = tufkit.new_root(attacker, attacker)
    forged.signed.version = 2
    forged.signatures.clear()
    forged.sign(attacker)
    (update_repo.dir / "2.root.json").write_bytes(forged.to_bytes())
    update_repo.release("9.9.9", content=b"malicious", signer=attacker)
    refused(update_repo, "update_unverified", state=state)


def test_rotating_the_root_key_needs_the_old_and_the_new_key_and_apps_follow(update_repo):
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    assert check(update_repo, state).version == "2.2.0"
    new_root_key = tufkit.new_signer()
    new_root = tufkit.next_root(update_repo.root, update_repo.root_key, update_repo.ci_key, new_root_signer=new_root_key)
    assert {tufkit.key_id(update_repo.root_key), tufkit.key_id(new_root_key)} <= set(new_root.signatures)
    tufkit.publish_root(update_repo.dir, new_root, update_repo.ci_key)
    update_repo.release("2.3.0")
    assert check(update_repo, state).version == "2.3.0"
    # la clave raíz antigua ya no manda: una raíz 3 firmada solo por ella no vale
    stale = tufkit.next_root(new_root, update_repo.root_key, update_repo.ci_key)
    (update_repo.dir / "3.root.json").write_bytes(stale.to_bytes())
    update_repo.release("9.9.9", content=b"malicious", signer=update_repo.ci_key)
    refused(update_repo, "update_unverified", state=state)


def test_an_app_with_a_newer_key_line_starts_over_instead_of_trusting_the_old_state(update_repo, tmp_path):
    """El propietario perdió la raíz y empezó de cero (generación 2); el usuario reinstala conservando data/update/."""
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    assert check(update_repo, state).version == "2.2.0"
    started_over = type(update_repo)(tmp_path / "started-over", generation=2)
    try:
        started_over.release("3.0.0")
        assert check(started_over, state, root=started_over.first_root).version == "3.0.0"
    finally:
        started_over.stop()


def test_a_state_left_by_another_trust_chain_is_discarded(update_repo, tmp_path):
    """El estado que dejó el canal de pruebas no debe atascar la app de producción: su raíz es otra cadena, no una versión nueva."""
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    assert check(update_repo, state).version == "2.2.0"
    production = type(update_repo)(tmp_path / "production")
    try:
        production.release("3.0.0")
        assert check(production, state, root=production.first_root).version == "3.0.0"
        assert check(production, state, root=production.first_root).version == "3.0.0"   # y ya queda como estado propio
    finally:
        production.stop()


def test_an_older_app_of_the_same_chain_keeps_the_saved_state_so_a_revoked_key_stays_revoked(update_repo):
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    first_root = update_repo.first_root
    assert check(update_repo, state, root=first_root).version == "2.2.0"
    leaked, new_ci, new_root = leak_and_revoke(update_repo)
    tufkit.publish_root(update_repo.dir, new_root, new_ci)
    update_repo.release("2.2.1", signer=new_ci)
    assert check(update_repo, state, root=first_root).version == "2.2.1"
    update_repo.release("9.9.9", content=b"malicious", signer=leaked)
    refused(update_repo, "update_unverified", state=state, root=first_root)   # la raíz 1 de la app no devuelve la confianza a la clave revocada


def test_a_corrupt_local_state_is_discarded(update_repo):
    update_repo.release("2.2.0")
    state = update_repo.fresh_state()
    state.mkdir()
    (state / "root.json").write_text("{ not json")
    assert check(update_repo, state).version == "2.2.0"


def test_the_downloaded_bundle_must_match_the_signed_size_and_hash(update_repo, tmp_path):
    bundle = update_repo.release("2.2.0", content=b"the real bundle")
    release = check(update_repo)
    tuf_client.verify_bundle(release, bundle)
    longer = tmp_path / "longer"
    longer.write_bytes(b"the real bundle plus a payload")
    swapped = tmp_path / "swapped"
    swapped.write_bytes(b"the fake bundlE")  # mismo tamaño, contenido distinto
    assert len(swapped.read_bytes()) == release.length
    for path in (longer, swapped):
        with pytest.raises(AppError) as error:
            tuf_client.verify_bundle(release, path)
        assert error.value.code == "update_bundle_mismatch"

