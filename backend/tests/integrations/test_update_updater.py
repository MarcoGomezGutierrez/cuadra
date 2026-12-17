import time

import pytest

from app.exceptions import AppError
from app.integrations.update import updater

FAKE = {
    "update.sh": '#!/usr/bin/env bash\necho "$0|$1|$2|$3" > "$1/marker.txt"\n',
    "update.ps1": 'param([string]$Dir, [string]$Version, [string]$Port)\n"$PSCommandPath|$Dir|$Version|$Port" | Set-Content "$Dir\\marker.txt"\n',
}


def make_app(tmp_path):
    app = tmp_path / "install" / "app"
    (app / "scripts").mkdir(parents=True)
    (app / "scripts" / updater.SCRIPT).write_text(FAKE[updater.SCRIPT])
    return app


def test_the_installed_updater_is_copied_out_of_app_and_started_with_its_arguments(tmp_path):
    app = make_app(tmp_path)
    work = tmp_path / "data" / "update" / "run"
    updater.start(app, "v2.2.0", "8737", work)
    marker = tmp_path / "install" / "marker.txt"
    for _ in range(100):
        if marker.exists() and marker.read_text().strip():
            break
        time.sleep(0.1)
    script, directory, version, port = marker.read_text().strip().split("|")
    assert script.replace("\\", "/").endswith("/update/run/" + updater.SCRIPT)   # la copia privada, no la de app/
    assert (directory.replace("\\", "/"), version, port) == ((tmp_path / "install").as_posix().replace("\\", "/"), "2.2.0", "8737")


def test_the_updater_does_not_start_inside_app_so_that_windows_can_rename_it(tmp_path, monkeypatch):
    started = {}
    monkeypatch.setattr(updater.subprocess, "Popen", lambda *args, **kwargs: started.update(kwargs))
    updater.start(make_app(tmp_path), "2.2.0", "8737", tmp_path / "data" / "update" / "run")
    assert started["cwd"] == str(tmp_path / "install")   # la carpeta de trabajo heredada sería app/backend y bloquearía el cambio


def test_an_installation_without_an_updater_or_with_a_bad_port_cannot_start_one(tmp_path):
    bare = tmp_path / "install" / "app"
    bare.mkdir(parents=True)
    with pytest.raises(AppError) as error:
        updater.start(bare, "2.2.0", "8737", tmp_path / "run")
    assert error.value.code == "update_no_updater"
    with pytest.raises(AppError):
        updater.start(make_app(tmp_path), "2.2.0", "8737; rm -rf /", tmp_path / "run2")


def test_a_version_that_is_not_a_version_is_never_passed_on(tmp_path):
    with pytest.raises(ValueError):
        updater.start(make_app(tmp_path), "2.2.0; calc", "8737", tmp_path / "run")
