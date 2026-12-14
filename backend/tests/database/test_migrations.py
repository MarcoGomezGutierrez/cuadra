import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.controllers.web_controller import mount_web
from app.database import migrations


def sqlite_engine(path):
    return create_engine(f"sqlite:///{path.as_posix()}")


def version(path):
    with sqlite3.connect(path) as conn:
        return conn.execute("PRAGMA user_version").fetchone()[0]


def test_new_database_gets_the_latest_version(tmp_path):
    db = tmp_path / "cuadra.db"
    migrations.prepare(sqlite_engine(db))
    assert version(db) == migrations.latest()


def test_migration_keeps_data_and_makes_a_backup(tmp_path, monkeypatch):
    db = tmp_path / "cuadra.db"
    engine = sqlite_engine(db)
    migrations.prepare(engine)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO projects (name, color, active) VALUES ('Aedas', '#0f6fff', 1)"))
    monkeypatch.setitem(migrations.MIGRATIONS, 2, lambda c: c.exec_driver_sql("ALTER TABLE projects ADD COLUMN note TEXT DEFAULT ''"))
    migrations.prepare(engine)
    assert version(db) == 2
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT name, note FROM projects").fetchall() == [("Aedas", "")]
    backups = list((tmp_path / "backups").glob("cuadra-v1-*.db"))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as conn:
        assert conn.execute("SELECT name FROM projects").fetchall() == [("Aedas",)]


def test_failed_migration_keeps_the_old_version_and_the_backup(tmp_path, monkeypatch):
    db = tmp_path / "cuadra.db"
    engine = sqlite_engine(db)
    migrations.prepare(engine)

    def broken(conn):
        raise ValueError("boom")

    monkeypatch.setitem(migrations.MIGRATIONS, 2, broken)
    with pytest.raises(RuntimeError, match="a salvo"):
        migrations.prepare(engine)
    assert version(db) == 1
    assert len(list((tmp_path / "backups").glob("*.db"))) == 1


def test_database_from_a_newer_app_is_refused_and_untouched(tmp_path):
    db = tmp_path / "cuadra.db"
    engine = sqlite_engine(db)
    migrations.prepare(engine)
    with sqlite3.connect(db) as conn:
        conn.execute("PRAGMA user_version=99")
    with pytest.raises(migrations.DatabaseTooNew):
        migrations.prepare(engine)
    assert version(db) == 99


def test_only_the_last_backups_are_kept(tmp_path, monkeypatch):
    db = tmp_path / "cuadra.db"
    engine = sqlite_engine(db)
    migrations.prepare(engine)
    monkeypatch.setattr(migrations, "KEEP_BACKUPS", 2)
    for n in range(2, 6):
        monkeypatch.setitem(migrations.MIGRATIONS, n, lambda c: None)
        migrations.prepare(engine)
    assert len(list((tmp_path / "backups").glob("*.db"))) <= 2


def test_web_files_are_served_and_unknown_routes_fall_back_to_index(tmp_path):
    web = tmp_path / "web"
    (web / "assets").mkdir(parents=True)
    (web / "index.html").write_text("<html>app</html>")
    (web / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("no")
    application = FastAPI()
    mount_web(application, str(web))
    c = TestClient(application)
    assert c.get("/assets/app.js").text == "console.log(1)"
    assert c.get("/planning").text == "<html>app</html>"
    assert c.get("/api/unknown").status_code == 404
    assert "secret" not in c.get("/..%2fsecret.txt").text
    assert "secret" not in c.get("/../secret.txt").text


def test_manual_backup_is_a_consistent_copy(tmp_path, monkeypatch):
    from app.config import settings as config
    from app.database import backup

    db = tmp_path / "cuadra.db"
    engine = sqlite_engine(db)
    migrations.prepare(engine)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO projects (name, color, active) VALUES ('Aedas', '#0f6fff', 1)"))
    monkeypatch.setattr(config.env(), "data_dir", str(tmp_path))
    copy = backup.make()
    with sqlite3.connect(copy) as conn:
        assert conn.execute("SELECT name FROM projects").fetchall() == [("Aedas",)]
