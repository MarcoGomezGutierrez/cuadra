import pytest

from app.services import update_engine as engine


def test_bundle_of_each_system():
    assert engine.bundle_file("Windows", "AMD64") == "cuadra-windows-x64.zip"
    assert engine.bundle_file("Darwin", "arm64") == "cuadra-macos-arm64.tar.gz"
    assert engine.bundle_file("Linux", "x86_64") == "cuadra-linux-x64.tar.gz"
    assert engine.bundle_file("Darwin", "x86_64") is None  # el bundle de macOS es solo Apple Silicon
    assert engine.bundle_file("FreeBSD", "amd64") is None


@pytest.mark.parametrize("installed, latest, dismissed, manual, expected", [
    ("2.1.0", "2.2.0", "", False, "2.2.0"),
    ("2.1.0", "v2.2.0", "", False, "2.2.0"),
    ("2.1.0", "2.1.0", "", True, None),            # nunca la misma
    ("2.2.0", "2.1.0", "", True, None),            # nunca una anterior
    ("2.1.0", None, "", False, None),
    ("dev", "2.2.0", "", True, None),              # una compilación de desarrollo no actualiza
    (None, "2.2.0", "", True, None),
    ("2.1.0", "2.2.0", "2.2.0", False, None),      # descartada: el aviso automático no vuelve
    ("2.1.0", "2.2.0", "v2.2.0", False, None),
    ("2.1.0", "2.2.0", "2.2.0", True, "2.2.0"),    # la comprobación manual sí la ofrece
    ("2.1.0", "2.3.0", "2.2.0", False, "2.3.0"),   # una versión más nueva que la descartada vuelve a avisar
])
def test_which_version_is_offered(installed, latest, dismissed, manual, expected):
    assert engine.offer(installed, latest, dismissed, manual) == expected
