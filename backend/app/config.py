from functools import lru_cache

from pydantic_settings import BaseSettings


class Env(BaseSettings):
    database_url: str = "postgresql+psycopg://cuadra:cuadra@db:5432/cuadra"
    app_secret_key: str = ""
    allowed_hosts: str = "localhost,127.0.0.1"
    timezone: str = "Europe/Madrid"


@lru_cache
def env() -> Env:
    e = Env()
    if len(e.app_secret_key) < 32:
        raise RuntimeError("APP_SECRET_KEY debe tener al menos 32 caracteres (la genera el lanzador).")
    return e
