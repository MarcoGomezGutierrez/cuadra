from pathlib import Path

from app.config import settings


def test_development_data_goes_to_backend_data_not_to_the_installed_app():
    backend = Path(__file__).resolve().parents[2]
    assert settings.DEFAULT_DATA_DIR == backend / "data"
