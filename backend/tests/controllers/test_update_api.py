"""Comprobar actualizaciones: rutas y servicio contra metadatos firmados reales servidos por HTTP local."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.constants import update as paths
from app.database.base import Base
from app.database.session import engine
from app.main import app
from app.services import update_service

H = {"x-cuadra": "1"}


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app, base_url="http://localhost") as c:
        c.post("/api/auth/setup", json={"password": "secreta123"}, headers=H)
        yield c


@pytest.fixture()
def installed(tmp_path, monkeypatch, update_repo):
    """Una instalación de la versión 2.1.0 en Linux que mira al repositorio de metadatos de prueba."""
    app_root, constants = tmp_path / "app", tmp_path / "constants"
    app_root.mkdir()
    constants.mkdir()
    (app_root / "VERSION").write_text("2.1.0\n")
    (app_root / "REPO").write_text("owner/repo\n")
    (constants / "update_root.json").write_bytes(update_repo.first_root)
    monkeypatch.setattr(paths, "APP_ROOT", app_root)
    monkeypatch.setattr(paths, "CONSTANTS", constants)
    monkeypatch.setattr(update_service, "_urls", lambda repo, channel: (update_repo.url, update_repo.url + "/targets"))
    monkeypatch.setattr(update_service, "env", lambda: SimpleNamespace(data_dir=str(tmp_path / "data")))
    monkeypatch.setattr(update_service, "system", lambda: "Linux")
    monkeypatch.setattr(update_service, "machine", lambda: "x86_64")
    monkeypatch.setattr(update_service.releases, "notes", lambda repo, version: f"Notes of {version}")
    update_service.forget()
    update_service.update_progress.reset()
    yield SimpleNamespace(root=app_root, constants=constants, repo=update_repo)
    update_service.forget()
    update_service.update_progress.reset()


def check(client, manual=False, refresh=False):
    return client.post("/api/update/check", json={"manual": manual, "refresh": refresh}, headers=H)


def test_every_route_needs_the_session(installed):
    with TestClient(app, base_url="http://localhost") as anonymous:
        assert anonymous.get("/api/update").status_code == 401
        assert anonymous.get("/api/update/progress").status_code == 401
        assert anonymous.post("/api/update/check", json={}, headers=H).status_code == 401
        assert anonymous.post("/api/update/dismiss", json={"version": "2.2.0"}, headers=H).status_code == 401
        assert anonymous.put("/api/settings/updates", json={"check_on_start": False}, headers=H).status_code == 401


def test_health_reports_the_installed_version(client, installed):
    assert client.get("/api/health").json()["version"] == "2.1.0"
    (installed.root / "VERSION").unlink()
    assert client.get("/api/health").json()["version"] is None


def test_a_development_build_neither_checks_nor_installs(client, installed):
    (installed.root / "VERSION").write_text("dev\n")
    assert client.get("/api/update").json()["development"] is True
    assert check(client, manual=True).json()["state"] == "development"


def test_a_newer_signed_release_is_offered_with_its_notes(client, installed):
    installed.repo.release("2.2.0")
    result = check(client).json()
    assert (result["state"], result["version"], result["notes"]) == ("available", "2.2.0", "Notes of 2.2.0")
    assert result["installed"] == "2.1.0" and result["checked_at"]


@pytest.mark.parametrize("latest", ["2.1.0", "2.0.0"])
def test_the_same_or_an_older_version_is_never_offered(client, installed, latest):
    installed.repo.release(latest)
    assert check(client, manual=True).json()["state"] == "up_to_date"


def test_no_release_published_yet_means_up_to_date(client, installed):
    assert check(client).json()["state"] == "up_to_date"


def test_a_dismissed_version_stays_available_but_mutes_the_automatic_prompt(client, installed):
    installed.repo.release("2.2.0")
    assert check(client).json()["muted"] is False
    assert client.post("/api/update/dismiss", json={"version": "v2.2.0"}, headers=H).json()["dismissed_version"] == "2.2.0"
    automatic = check(client).json()
    assert automatic["state"] == "available" and automatic["version"] == "2.2.0"   # el indicador del menú sigue sabiéndolo
    assert automatic["muted"] is True and automatic["notes"] == ""                  # pero la ventana se calla
    assert check(client, manual=True).json()["muted"] is False
    installed.repo.release("2.3.0")
    update_service.forget()
    newer = check(client).json()
    assert newer["version"] == "2.3.0" and newer["muted"] is False                  # una versión más nueva vuelve a preguntar


def test_dismissing_something_that_is_not_a_version_is_refused(client, installed):
    assert client.post("/api/update/dismiss", json={"version": "../x"}, headers=H).status_code == 422


def test_the_setting_to_check_on_open_is_respected_and_the_manual_check_ignores_it(client, installed):
    installed.repo.release("2.2.0")
    assert client.put("/api/settings/updates", json={"check_on_start": False}, headers=H).json()["check_on_start"] is False
    assert check(client).json()["state"] == "disabled"
    assert check(client, manual=True).json()["state"] == "available"
    assert client.get("/api/update").json()["check_on_start"] is False


def test_check_on_open_is_on_by_default(client, installed):
    assert client.get("/api/update").json()["check_on_start"] is True


def test_the_automatic_check_fails_silently_and_the_manual_one_explains(client, installed):
    installed.repo.stop()
    result = check(client).json()
    assert result["state"] == "unavailable" and result["code"] == "update_unreachable"
    manual = check(client, manual=True)
    assert manual.status_code == 502 and manual.json()["code"] == "update_unreachable"


def test_the_automatic_check_is_remembered_for_the_session_and_the_manual_one_asks_again(client, installed):
    installed.repo.release("2.2.0")
    assert check(client).json()["version"] == "2.2.0"
    installed.repo.stop()
    assert check(client).json()["version"] == "2.2.0"           # de la memoria, sin red
    assert check(client, manual=True).status_code == 502


def test_an_installation_without_a_root_or_a_repository_cannot_check(client, installed):
    (installed.constants / "update_root.json").unlink()
    result = check(client, manual=True).json()
    assert (result["state"], result["code"]) == ("unavailable", "update_not_configured")
    assert client.get("/api/update").json()["configured"] is False


def test_a_prerelease_is_never_offered_in_production(client, installed):
    installed.repo.release("2.2.0-rc1")
    assert check(client, manual=True).status_code == 502          # latest.json no puede ser una prerelease


def test_the_test_channel_offers_prereleases_with_its_own_root(client, installed):
    (installed.root / "CHANNEL").write_text("test\n")
    (installed.constants / "update_root_test.json").write_bytes(installed.repo.first_root)
    installed.repo.release("2.2.0-rc2")
    assert (check(client).json()["version"], client.get("/api/update").json()["channel"]) == ("2.2.0-rc2", "test")


def test_a_release_signed_by_an_unlisted_key_is_not_offered(client, installed):
    from tufkit import new_signer
    installed.repo.release("9.9.9", signer=new_signer())
    assert check(client, manual=True).json()["code"] == "update_unverified"


# --- instalar ---------------------------------------------------------------------------------------------------------

import io  # noqa: E402
import tarfile  # noqa: E402

from app.exceptions import AppError  # noqa: E402

BUNDLE = "cuadra-linux-x64.tar.gz"


def bundle_bytes(version="2.2.0", extra=(), main=True):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        files = [("VERSION", f"{version}\n".encode())] + ([("backend/app/main.py", b"app")] if main else []) + list(extra)
        for name, data in files:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return out.getvalue()


@pytest.fixture()
def staged(installed, monkeypatch):
    """Un release firmado cuyo paquete 'se descarga' de un diccionario, y un actualizador que solo se anota."""
    calls = SimpleNamespace(downloaded=[], started=[], payload=None, seen=[])

    def fake_download(url, destination, max_bytes, on_progress=None):
        calls.downloaded.append((url, max_bytes))
        destination.write_bytes(calls.payload)
        on_progress(len(calls.payload) // 2)
        calls.seen.append(update_service.progress())   # lo que vería la pantalla de actualización a mitad de la descarga

    monkeypatch.setattr(update_service.download, "download", fake_download)
    monkeypatch.setattr(update_service.updater, "start", lambda root, version, port, work: calls.started.append((root, version, port, work)))
    calls.payload = bundle_bytes()
    installed.repo.release("2.2.0", content=calls.payload)
    installed.calls = calls
    return installed


def install(client):
    return client.post("/api/update/install", headers=H)


def test_installing_downloads_verifies_extracts_next_to_app_and_starts_the_updater(client, staged):
    response = install(client)
    assert response.status_code == 202 and response.json() == {"state": "installing", "version": "2.2.0"}
    url, limit = staged.calls.downloaded[0]
    assert url == "https://github.com/owner/repo/releases/download/v2.2.0/cuadra-linux-x64.tar.gz" and limit == len(staged.calls.payload)
    new = staged.root.parent / "app.new"
    assert (new / "VERSION").read_text().strip() == "2.2.0" and (new / "backend/app/main.py").exists()
    root, version, port, work = staged.calls.started[0]
    assert (root, version, port) == (staged.root, "2.2.0", "8737") and work.name == "run"
    assert not list((work.parent / "download").iterdir())      # el paquete descargado no se queda


def test_the_progress_follows_the_installation_and_is_idle_before_and_after_a_failure(client, staged):
    assert client.get("/api/update/progress").json() == {"phase": "idle", "received": 0, "total": 0, "elapsed": 0}
    assert install(client).status_code == 202
    halfway = staged.calls.seen[0]
    size = len(staged.calls.payload)
    assert (halfway["phase"], halfway["received"], halfway["total"]) == ("downloading", size // 2, size)
    assert client.get("/api/update/progress").json()["phase"] == "launching"   # el actualizador ya está lanzado
    staged.calls.payload = bundle_bytes() + b"tampered"
    install(client)
    assert client.get("/api/update/progress").json()["phase"] == "idle"        # un fallo no deja una barra a medias


def test_nothing_is_installed_when_there_is_nothing_newer(client, staged):
    (staged.root / "VERSION").write_text("2.2.0\n")
    assert install(client).json()["code"] == "update_none"
    assert staged.calls.downloaded == [] and staged.calls.started == []


def test_a_package_that_is_not_the_signed_one_is_refused_and_leaves_nothing(client, staged):
    staged.calls.payload = bundle_bytes() + b"tampered"
    response = install(client)
    assert response.status_code == 502 and response.json()["code"] == "update_bundle_mismatch"
    assert not (staged.root.parent / "app.new").exists() and staged.calls.started == []


def test_a_signed_package_with_another_version_inside_is_refused(client, installed, monkeypatch):
    payload = bundle_bytes(version="9.9.9")
    installed.repo.release("2.2.0", content=payload)
    monkeypatch.setattr(update_service.download, "download", lambda url, destination, max_bytes, on_progress=None: destination.write_bytes(payload))
    started = []
    monkeypatch.setattr(update_service.updater, "start", lambda *args: started.append(args))
    response = install(client)
    assert response.json()["code"] == "update_wrong_package" and started == [] and not (installed.root.parent / "app.new").exists()


def test_a_signed_package_without_the_code_is_refused(client, installed, monkeypatch):
    payload = bundle_bytes(main=False)
    installed.repo.release("2.2.0", content=payload)
    monkeypatch.setattr(update_service.download, "download", lambda url, destination, max_bytes, on_progress=None: destination.write_bytes(payload))
    assert install(client).json()["code"] == "update_wrong_package"


def test_a_signed_but_unsafe_package_is_refused(client, installed, monkeypatch):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        info = tarfile.TarInfo("../escape")
        info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    payload = out.getvalue()
    installed.repo.release("2.2.0", content=payload)
    monkeypatch.setattr(update_service.download, "download", lambda url, destination, max_bytes, on_progress=None: destination.write_bytes(payload))
    response = install(client)
    assert response.json()["code"] == "update_unsafe_archive"
    assert not (installed.root.parent / "app.new").exists() and not (installed.root.parent.parent / "escape").exists()


def test_a_download_that_fails_leaves_the_installation_as_it_was(client, staged, monkeypatch):
    def broken(url, destination, max_bytes, on_progress=None):
        raise AppError(502, "down", "update_unreachable")

    monkeypatch.setattr(update_service.download, "download", broken)
    (staged.root.parent / "app.new").mkdir()           # restos de un intento anterior
    assert install(client).json()["code"] == "update_unreachable"
    assert not (staged.root.parent / "app.new").exists() and staged.calls.started == []


def test_without_enough_free_space_nothing_is_downloaded(client, staged, monkeypatch):
    monkeypatch.setattr(update_service.shutil, "disk_usage", lambda path: SimpleNamespace(free=10))
    response = install(client)
    assert response.status_code == 507 and response.json()["code"] == "update_no_space" and staged.calls.downloaded == []


def test_only_one_update_runs_at_a_time(client, staged):
    assert update_service._installing.acquire(blocking=False)
    try:
        response = install(client)
    finally:
        update_service._installing.release()
    assert response.status_code == 409 and response.json()["code"] == "update_in_progress"
    assert staged.calls.downloaded == []


def test_a_development_copy_or_a_folder_that_is_not_an_installation_cannot_install(client, staged, tmp_path, monkeypatch):
    (staged.root / "VERSION").write_text("dev\n")
    assert install(client).json()["code"] == "update_not_installed"
    (staged.root / "VERSION").write_text("2.1.0\n")
    other = tmp_path / "checkout"
    other.mkdir()
    for name in ("VERSION", "REPO"):
        (other / name).write_text((staged.root / name).read_text())
    monkeypatch.setattr(paths, "APP_ROOT", other)
    assert install(client).json()["code"] == "update_not_installed"


def test_install_needs_the_session(staged):
    with TestClient(app, base_url="http://localhost") as anonymous:
        assert anonymous.post("/api/update/install", headers=H).status_code == 401


def test_the_last_result_of_the_updater_is_reported(client, staged, tmp_path):
    log = tmp_path / "data" / "update.log"
    log.parent.mkdir(parents=True)
    assert client.get("/api/update").json()["last_result"] is None
    log.write_text("2026-12-16T10:00:00Z moving app\n2026-12-16T10:00:09Z RESULT failed 2.2.0 the new version did not answer\n")
    assert client.get("/api/update").json()["last_result"] == {"ok": False, "detail": "2.2.0 the new version did not answer"}
    log.write_text("2026-12-16T10:00:09Z RESULT ok 2.2.0\n")
    assert client.get("/api/update").json()["last_result"] == {"ok": True, "detail": "2.2.0"}


def test_a_failure_is_not_reported_once_that_version_or_a_newer_one_is_installed(client, installed):
    log = installed.root.parent / "data" / "update.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("2026-12-16T10:00:09Z RESULT failed 2.2.0-rc2 could not move the old version away\n")
    for version, shown in ("2.1.0", True), ("2.2.0-rc1", True), ("2.2.0-rc2", False), ("2.2.0-rc3", False), ("2.2.0", False):
        (installed.root / "VERSION").write_text(version + "\n")
        reported = client.get("/api/update").json()["last_result"]
        assert (reported is not None) is shown, version


def test_the_saved_answer_is_reused_until_the_app_is_opened_again(client, installed):
    assert check(client).json()["state"] == "up_to_date"           # nada publicado todavía
    installed.repo.release("2.2.0")
    assert check(client).json()["state"] == "up_to_date"           # recargar la pantalla no vuelve a preguntar
    opened = check(client, refresh=True).json()                    # abrir la aplicación sí
    assert opened["state"] == "available" and opened["version"] == "2.2.0"
    assert check(client).json()["version"] == "2.2.0"              # y la respuesta renovada queda guardada


def test_refreshing_still_respects_the_settings_and_the_dismissed_version(client, installed):
    installed.repo.release("2.2.0")
    client.post("/api/update/dismiss", json={"version": "2.2.0"}, headers=H)
    muted = check(client, refresh=True).json()
    assert muted["version"] == "2.2.0" and muted["muted"] is True   # sigue en el menú, sin ventana
    client.put("/api/settings/updates", json={"check_on_start": False}, headers=H)
    assert check(client, refresh=True).json()["state"] == "disabled"


def test_refreshing_does_not_report_a_failure_of_the_automatic_check(client, installed, monkeypatch):
    def broken(*args, **kwargs):
        raise update_service.AppError(503, "down", "update_unreachable")

    monkeypatch.setattr(update_service.tuf_client, "find_release", broken)
    assert check(client, refresh=True).json()["state"] == "unavailable"
    assert check(client, manual=True).status_code == 503
