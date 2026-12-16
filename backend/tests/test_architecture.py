"""Vigila las capas del backend (ver "Backend structure" en CLAUDE.md): cada capa solo importa hacia abajo."""
import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "app"

# capa -> módulos que NO puede importar
FORBIDDEN = {
    "controllers": ["app.repository", "app.integrations", "sqlalchemy.select", "sqlalchemy.delete"],
    "services": ["fastapi", "starlette", "app.controllers", "app.middleware"],
    "repository": ["fastapi", "starlette", "app.controllers", "app.services", "app.integrations", "app.schemas"],
    "integrations": ["fastapi", "starlette", "sqlalchemy", "app.controllers", "app.services", "app.repository", "app.models"],
    "models": ["fastapi", "app.controllers", "app.services", "app.repository", "app.schemas", "app.integrations"],
    "schemas": ["fastapi", "sqlalchemy", "app.controllers", "app.services", "app.repository", "app.models", "app.integrations"],
}


def imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
            found |= {f"{node.module}.{a.name}" for a in node.names}
    return found


def violations(layer: str) -> list[str]:
    bad = []
    for path in sorted((APP / layer).rglob("*.py")):
        for name in imports(path):
            if any(name == f or name.startswith(f + ".") for f in FORBIDDEN[layer]):
                bad.append(f"{path.relative_to(APP)} imports {name}")
    return bad


@pytest.mark.parametrize("layer", FORBIDDEN)
def test_layer_does_not_import_what_it_must_not(layer):
    assert violations(layer) == []


def test_only_services_commit_the_transaction():
    offenders = [str(p.relative_to(APP)) for layer in ("repository", "controllers", "integrations")
                 for p in (APP / layer).glob("*.py") if ".commit(" in p.read_text(encoding="utf-8")]
    assert offenders == []


def test_main_only_wires_the_application():
    tree = ast.parse((APP / "main.py").read_text(encoding="utf-8"))
    classes = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    routes = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
              for d in n.decorator_list if isinstance(d, ast.Call) and getattr(d.func, "attr", "") in
              {"get", "post", "put", "patch", "delete"}]
    assert classes == [] and routes == []
