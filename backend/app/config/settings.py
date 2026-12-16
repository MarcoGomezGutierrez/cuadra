import secrets
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings

# Sin configuración, los datos van a backend/data: así el desarrollo nunca toca los datos de la app instalada.
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"  # backend/data


class Env(BaseSettings):
    data_dir: str = ""        # carpeta de datos: base de datos, clave y copias de seguridad
    database_url: str = ""    # vacío = SQLite en la carpeta de datos
    app_secret_key: str = ""  # vacío = se genera y se guarda en la carpeta de datos
    web_dir: str = ""         # web ya compilada que sirve la propia aplicación; vacío = no la sirve
    allowed_hosts: str = "localhost,127.0.0.1"
    timezone: str = "Europe/Madrid"


def _secret_from(directory: Path) -> str:
    """La clave cifra el token de Jira y firma las sesiones: se crea una vez y no cambia."""
    path = directory / "secret.key"
    if path.exists():
        return path.read_text().strip()
    key = secrets.token_hex(32)
    path.write_text(key)
    try:
        path.chmod(0o600)
    except OSError:
        pass  # en Windows la carpeta del usuario ya es privada
    return key


@lru_cache
def env() -> Env:
    e = Env()
    directory = Path(e.data_dir) if e.data_dir else DEFAULT_DATA_DIR
    directory.mkdir(parents=True, exist_ok=True)
    e.data_dir = str(directory)
    if not e.database_url:
        e.database_url = f"sqlite:///{(directory / 'cuadra.db').as_posix()}"
    if not e.app_secret_key:
        e.app_secret_key = _secret_from(directory)
    if len(e.app_secret_key) < 32:
        raise RuntimeError("APP_SECRET_KEY debe tener al menos 32 caracteres.")
    return e
