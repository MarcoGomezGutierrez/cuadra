"""Las pruebas siempre usan una carpeta de datos temporal: nunca tocan datos reales."""
import os
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="cuadra-test-")
os.environ["APP_SECRET_KEY"] = "test-secret-key-0123456789-abcdefghij"
for name in ("DATABASE_URL", "WEB_DIR"):
    os.environ.pop(name, None)

import pytest  # noqa: E402

# Resumen mensual inventado con el mismo formato que el PDF de Sesame: lunes con dos tramos, martes sin tramos
# en modo web, vacaciones, un festivo suelto y un día todavía abierto. Sin datos reales.
SAMPLE_HEADER = """Resumen de tiempo trabajado
Del 1 de marzo de 2026 al 10 de marzo de 2026
Persona trabajadora
Nombre de Ejemplo
DNI
00000000T
Centro de trabajo
—
Departamento
Departamento de ejemplo
Tiempo teórico
32:45h
Tiempo trabajado
24:05h
Saldo del periodo
-08:40h
Saldo acumulado
+01:10hDel año, desde el 01/01/2026
Fechas Entrada/Salida Descanso Tiempo trabajado Tiempo teórico Saldo Modo"""

SAMPLE_BODY = """SEMANA · 01 – 01 MAR — — —
Dom 01
Sin tiempo teórico — — — — —
SEMANA · 02 – 08 MAR 24:05h 24:00h +00:05h
Lunes 02/03/2026 07:30 / 16:35 — 08:45h 08:45h 00:00h
Trabajo - Normal 07:30 / 13:00 — 05:30h Biométrico
Trabajo - Teletrabajo 13:20 / 16:35 — 03:15h Web
Martes 03/03/2026 07:30 / 16:20 — 08:50h 08:45h +00:05h Web
Mié 04 – jue 05
Vacaciones · 2 días — — — — —
Viernes 06/03/2026 07:30 / 14:00 — 06:30h 06:30h 00:00h Biométrico
Sáb 07 – dom 08
Sin tiempo teórico · 2 días — — — — —
SEMANA · 09 – 10 MAR 00:00h 08:45h -08:45h
Lun 09
Festivo · 1 día — — — — —
Martes 10/03/2026 07:30 / — — 00:00h 08:45h -08:45h Biométrico
TOTAL DEL PERIODO 24:05h 32:45h -08:40h"""

SAMPLE_FOOTER = """Este documento es informativo. Recoge el tiempo trabajado durante el periodo indicado.
Generado automáticamente el 10/03/2026 a las 08:00 (CET) Empresa de ejemplo
Página 1 / 1"""

SAMPLE_TEXT = "\n".join((SAMPLE_HEADER, SAMPLE_BODY, SAMPLE_FOOTER))


def build_pdf(text: str) -> bytes:
    """PDF mínimo de una página con una línea de texto por línea (Helvetica, WinAnsi)."""
    escaped = [line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in text.splitlines()]
    body = b"BT /F1 8 Tf 10 TL 30 820 Td " + b" T* ".join(b"(" + line.encode("cp1252") + b") Tj" for line in escaped) + b" ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 5 0 R /Resources << /Font << /F1 4 0 R >> >> >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(body)).encode() + b" >>\nstream\n" + body + b"\nendstream",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode() + b"0000000000 65535 f \n"
    out += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets)
    return out + f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()


@pytest.fixture()
def sample_text():
    return SAMPLE_TEXT


@pytest.fixture()
def pdf():
    return build_pdf


# --- Metadatos firmados de actualización: una carpeta real servida por HTTP local, para usar el cliente de verdad ---
import functools  # noqa: E402
import http.server  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "update"))
import tufkit  # noqa: E402


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory: Path):
    """Sirve una carpeta por HTTP local. Devuelve (servidor, url); el que llama lo para con server.shutdown()."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(directory)))
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


class UpdateRepo:
    """Carpeta de metadatos + servidor HTTP local + las claves de prueba. `fresh_state()` es una app recién instalada."""

    def __init__(self, tmp_path: Path, generation: int = 1):
        self.dir = tmp_path / "repo"
        self.dir.mkdir(parents=True)
        self.tmp = tmp_path
        self.root_key = tufkit.new_signer()
        self.ci_key = tufkit.new_signer()
        self.root = tufkit.new_root(self.root_key, self.ci_key, generation_number=generation)
        tufkit.init_repo(self.dir, self.root, self.ci_key)
        self.first_root = tufkit.root_bytes(self.dir, 1)
        self.server, self.url = serve(self.dir)
        self._states = 0

    def fresh_state(self) -> Path:
        self._states += 1
        return self.tmp / f"state{self._states}"

    def release(self, version: str, bundle: str = "cuadra-linux-x64.tar.gz", content: bytes = b"bundle", signer=None) -> Path:
        path = self.tmp / f"{version}-{bundle}"
        path.write_bytes(content)
        tufkit.add_release(self.dir, signer or self.ci_key, version, {bundle: path})
        return path

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture()
def update_repo(tmp_path):
    repo = UpdateRepo(tmp_path)
    yield repo
    repo.stop()


@pytest.fixture()
def served():
    """serve(directorio) -> url, y al terminar la prueba para todos los servidores que arrancó."""
    servers = []

    def start(directory):
        server, url = serve(directory)
        servers.append(server)
        return url

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()
