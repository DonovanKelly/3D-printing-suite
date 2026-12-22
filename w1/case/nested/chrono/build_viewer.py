"""Bundle a self-contained local player with the real CAD meshes and solver traces."""

import base64
import gzip
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE.parent
preview = (CASE / "W1-Preview.html").read_text()
encoded = re.search(r'id="data">([^<]+)', preview).group(1)
meshes = json.loads(gzip.decompress(base64.b64decode(encoded)))
full = [m for m in meshes if not m[0].startswith(("Cut ", "Rim "))]
traces = json.loads((HERE / "results.json").read_text())
payload = json.dumps([traces, full], separators=(",", ":")).encode()
data = base64.b64encode(gzip.compress(payload, compresslevel=6, mtime=0)).decode()
code = subprocess.check_output(
    ["esbuild", "viewer.js", "--bundle", "--minify"], cwd=HERE, text=True
)
html = (HERE / "viewer.html").read_text().replace("MODEL_DATA", data).replace("VIEWER_CODE", code)
(CASE / "W1-Simulation.html").write_text(html)
