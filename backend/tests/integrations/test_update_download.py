import http.server
import threading

import pytest

from app.exceptions import AppError
from app.integrations.update import download


@pytest.mark.parametrize("url", ["https://github.com/o/r/releases/download/v1/x.zip",
                                 "https://objects.githubusercontent.com/x", "https://release-assets.githubusercontent.com/x"])
def test_github_servers_are_allowed(url):
    assert download.check_url(url) == url


@pytest.mark.parametrize("url", ["http://github.com/x", "https://evil.example/github.com", "https://github.com.evil.example/x",
                                 "https://notgithub.com/x", "https://evilgithubusercontent.com/x", "file:///etc/passwd", "ftp://github.com/x"])
def test_anything_else_is_refused(url):
    with pytest.raises(AppError) as error:
        download.check_url(url)
    assert error.value.code == "update_bad_host"


@pytest.fixture()
def server(monkeypatch):
    monkeypatch.setattr(download, "check_url", lambda url: url)   # el servidor de prueba es local y sin https
    served = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/file")
                self.end_headers()
            elif self.path == "/loop":
                self.send_response(302)
                self.send_header("Location", "/loop")
                self.end_headers()
            elif self.path == "/missing":
                self.send_response(404)
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(served["body"])

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
    yield served, f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def test_the_file_is_downloaded_following_redirects(tmp_path, server):
    served, url = server
    served["body"] = b"bundle bytes"
    download.download(url + "/redirect", tmp_path / "out", max_bytes=100)
    assert (tmp_path / "out").read_bytes() == b"bundle bytes"


def test_the_bytes_received_are_reported_while_downloading(tmp_path, server):
    served, url = server
    served["body"] = b"x" * 600_000
    seen = []
    download.download(url + "/file", tmp_path / "out", max_bytes=1_000_000, on_progress=seen.append)
    assert seen == sorted(seen) and seen[-1] == 600_000 and len(seen) > 1


def test_more_bytes_than_the_signed_size_are_refused(tmp_path, server):
    served, url = server
    served["body"] = b"x" * 50
    with pytest.raises(AppError) as error:
        download.download(url + "/file", tmp_path / "out", max_bytes=10)
    assert error.value.code == "update_bundle_mismatch"


def test_a_redirect_loop_and_a_missing_file_are_reported(tmp_path, server):
    _, url = server
    for path in ("/loop", "/missing"):
        with pytest.raises(AppError) as error:
            download.download(url + path, tmp_path / "out", max_bytes=10)
        assert error.value.code == "update_unreachable"


def test_a_redirect_to_a_server_that_is_not_allowed_is_refused(tmp_path, monkeypatch):
    class Hop:
        is_redirect = True
        next_request = type("R", (), {"url": "https://evil.example/x"})()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class Client:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, method, url):
            return Hop()

    monkeypatch.setattr(download.httpx, "Client", Client)
    with pytest.raises(AppError) as error:
        download.download("https://github.com/o/r/releases/download/v1/x", tmp_path / "out", max_bytes=10)
    assert error.value.code == "update_bad_host"
