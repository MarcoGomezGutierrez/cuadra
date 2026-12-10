"""Las pruebas siempre usan una carpeta de datos temporal: nunca tocan datos reales."""
import os
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="cuadra-test-")
os.environ["APP_SECRET_KEY"] = "test-secret-key-0123456789-abcdefghij"
for name in ("DATABASE_URL", "WEB_DIR"):
    os.environ.pop(name, None)
