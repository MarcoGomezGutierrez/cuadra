"""Progreso de la instalación en curso, para que la pantalla de actualización lo enseñe mientras la app sigue viva.

Vive en memoria: una instalación a la vez (`update_service` ya lo garantiza) y se pierde al reiniciar, que es justo cuando acaba.
"""
import threading
import time

PHASES = ("downloading", "verifying", "preparing", "launching")

_lock = threading.Lock()
_state: dict = {"phase": "idle", "received": 0, "total": 0, "started": 0.0}


def begin(total: int) -> None:
    with _lock:
        _state.update(phase="downloading", received=0, total=total, started=time.monotonic())


def received(count: int) -> None:
    with _lock:
        _state["received"] = count


def phase(name: str) -> None:
    assert name in PHASES, name
    with _lock:
        _state["phase"] = name


def reset() -> None:
    with _lock:
        _state.update(phase="idle", received=0, total=0, started=0.0)


def snapshot() -> dict:
    with _lock:
        elapsed = time.monotonic() - _state["started"] if _state["phase"] != "idle" else 0.0
        return {"phase": _state["phase"], "received": _state["received"], "total": _state["total"], "elapsed": round(elapsed, 1)}
