import io
import tarfile
import zipfile

import pytest

from app.exceptions import AppError
from app.integrations.update import archive


def make_tar(path, entries):
    with tarfile.open(path, "w:gz") as tar:
        for name, kind, payload in entries:
            info = tarfile.TarInfo(name)
            if kind == "file":
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
            elif kind == "dir":
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            elif kind == "sym":
                info.type, info.linkname = tarfile.SYMTYPE, payload
                tar.addfile(info)
            elif kind == "hard":
                info.type, info.linkname = tarfile.LNKTYPE, payload
                tar.addfile(info)
            elif kind == "dev":
                info.type = tarfile.CHRTYPE
                tar.addfile(info)
    return path


def refused(path, tmp_path):
    target = tmp_path / "out"
    with pytest.raises(AppError) as error:
        archive.extract(path, target)
    assert error.value.code == "update_unsafe_archive"
    assert not target.exists()  # no queda nada a medias


def test_a_normal_bundle_is_extracted_with_its_internal_links(tmp_path):
    bundle = make_tar(tmp_path / "b.tar.gz", [("./", "dir", b""), ("./python/bin/python3.13", "file", b"py"), ("./python/bin/python3", "sym", "python3.13"),
                                              ("./backend/app/main.py", "file", b"app")])
    archive.extract(bundle, tmp_path / "out")
    assert (tmp_path / "out/backend/app/main.py").read_bytes() == b"app"
    assert (tmp_path / "out/python/bin/python3").read_bytes() == b"py"  # un enlace; en Windows, sin privilegios, una copia


@pytest.mark.parametrize("name", ["../evil", "a/../../evil", "/etc/evil", "C:/evil", "C:evil", "a\\..\\evil", ""])
def test_a_tar_path_that_leaves_the_folder_is_refused(tmp_path, name):
    refused(make_tar(tmp_path / "b.tar.gz", [(name, "file", b"x")]), tmp_path)


def test_a_symlink_that_points_outside_is_refused(tmp_path):
    refused(make_tar(tmp_path / "b.tar.gz", [("link", "sym", "../../etc/passwd")]), tmp_path)
    refused(make_tar(tmp_path / "c.tar.gz", [("link", "sym", "/etc/passwd")]), tmp_path)


def test_a_file_written_through_a_link_is_refused(tmp_path):
    refused(make_tar(tmp_path / "b.tar.gz", [("link", "sym", "../outside"), ("link/evil", "file", b"x")]), tmp_path)


def test_hard_links_and_devices_are_refused(tmp_path):
    refused(make_tar(tmp_path / "b.tar.gz", [("a", "file", b"x"), ("b", "hard", "a")]), tmp_path)
    refused(make_tar(tmp_path / "c.tar.gz", [("tty", "dev", b"")]), tmp_path)


def test_too_many_files_or_too_much_data_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "MAX_FILES", 3)
    refused(make_tar(tmp_path / "b.tar.gz", [(f"f{i}", "file", b"x") for i in range(5)]), tmp_path)
    monkeypatch.setattr(archive, "MAX_FILES", 100)
    monkeypatch.setattr(archive, "MAX_BYTES", 10)
    refused(make_tar(tmp_path / "c.tar.gz", [("big", "file", b"x" * 50)]), tmp_path)


def test_a_corrupt_archive_is_refused(tmp_path):
    bad = tmp_path / "b.tar.gz"
    bad.write_bytes(b"this is not an archive")
    refused(bad, tmp_path)


def test_the_destination_must_not_exist(tmp_path):
    (tmp_path / "out").mkdir()
    with pytest.raises(AppError):
        archive.extract(make_tar(tmp_path / "b.tar.gz", [("a", "file", b"x")]), tmp_path / "out")


def make_zip(path, entries):
    with zipfile.ZipFile(path, "w") as z:
        for name, data, mode in entries:
            info = zipfile.ZipInfo(name)
            info.external_attr = mode << 16
            z.writestr(info, data)
    return path


def test_a_normal_zip_is_extracted(tmp_path):
    archive.extract(make_zip(tmp_path / "b.zip", [("backend/", b"", 0o40755), ("backend/app/main.py", b"app", 0o100644)]), tmp_path / "out")
    assert (tmp_path / "out/backend/app/main.py").read_bytes() == b"app"


@pytest.mark.parametrize("name", ["../evil", "/evil", "C:/evil", "a\\..\\evil", "a/../../evil"])
def test_a_zip_path_that_leaves_the_folder_is_refused(tmp_path, name):
    refused(make_zip(tmp_path / "b.zip", [(name, b"x", 0o100644)]), tmp_path)


def test_a_zip_symlink_and_a_zip_bomb_are_refused(tmp_path, monkeypatch):
    refused(make_zip(tmp_path / "b.zip", [("link", b"/etc/passwd", 0o120777)]), tmp_path)
    monkeypatch.setattr(archive, "MAX_BYTES", 10)
    refused(make_zip(tmp_path / "c.zip", [("big", b"x" * 50, 0o100644)]), tmp_path)
