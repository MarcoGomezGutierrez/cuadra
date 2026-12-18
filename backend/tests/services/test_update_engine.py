import pytest

from app.services import update_engine as engine


def test_bundle_of_each_system():
    assert engine.bundle_file("Windows", "AMD64") == "cuadra-windows-x64.zip"
    assert engine.bundle_file("Darwin", "arm64") == "cuadra-macos-arm64.tar.gz"
    assert engine.bundle_file("Linux", "x86_64") == "cuadra-linux-x64.tar.gz"
    assert engine.bundle_file("Darwin", "x86_64") is None  # el bundle de macOS es solo Apple Silicon
    assert engine.bundle_file("FreeBSD", "amd64") is None


@pytest.mark.parametrize("installed, latest, expected", [
    ("2.1.0", "2.2.0", "2.2.0"),
    ("2.1.0", "v2.2.0", "2.2.0"),
    ("2.1.0", "2.1.0", None),            # nunca la misma
    ("2.2.0", "2.1.0", None),            # nunca una anterior
    ("2.1.0", None, None),
    ("dev", "2.2.0", None),              # una compilación de desarrollo no actualiza
    (None, "2.2.0", None),
])
def test_which_version_is_offered(installed, latest, expected):
    assert engine.offer(installed, latest) == expected


@pytest.mark.parametrize("offered, dismissed, manual, expected", [
    ("2.2.0", "", False, False),
    ("2.2.0", "2.2.0", False, True),     # descartada: la ventana automática se calla
    ("2.2.0", "v2.2.0", False, True),
    ("2.2.0", "2.2.0", True, False),     # la comprobación manual nunca calla
    ("2.3.0", "2.2.0", False, False),    # una versión más nueva que la descartada vuelve a preguntar
])
def test_a_dismissed_version_mutes_only_the_automatic_prompt(offered, dismissed, manual, expected):
    assert engine.muted(offered, dismissed, manual) is expected
