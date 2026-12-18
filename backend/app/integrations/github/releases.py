"""Notas de una release de GitHub. Son texto sin confianza: solo se muestran, nunca deciden qué se instala."""
import httpx

from app.constants.update import CHECK_TIMEOUT_SECONDS, NOTES_MAX_CHARS, REPO_PATTERN


def notes(repo: str, version: str) -> str:
    """Las notas de la release v<version>, o "" si no hay red, no existe o falla algo: es información opcional."""
    if not REPO_PATTERN.match(repo):
        return ""
    try:
        response = httpx.get(f"https://api.github.com/repos/{repo}/releases/tags/v{version}", timeout=CHECK_TIMEOUT_SECONDS,
                             headers={"Accept": "application/vnd.github+json", "User-Agent": "cuadra-updater"})
        response.raise_for_status()
        body = response.json().get("body")
    except (httpx.HTTPError, ValueError, AttributeError):
        return ""
    return body[:NOTES_MAX_CHARS] if isinstance(body, str) else ""
