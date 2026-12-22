"""Bundle an offline viewer with the print meshes and the modeled release path."""

import base64
import gzip
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh as tm

from swing import ARMS, AXIS, HERE, NAME, level
from verify_swing import installed, motion, old_hardware, pivots


def packed(a, kind):
    return base64.b64encode(np.ascontiguousarray(a, dtype=kind).tobytes()).decode()


def collect():
    g = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    rows = []

    def add(name, color, mesh):
        m = tm.graph.smooth_shade(mesh, angle=np.radians(32))
        rows.append(
            [
                name,
                color,
                packed(m.vertices, "<f4"),
                packed(m.vertex_normals, "<f4"),
                packed(m.faces, "<u4"),
            ]
        )

    add("fixed", "shell", g["Cradle"])
    add("lid", "shell", g["Lid"])
    add("lid", "handle", g["Handle"])
    for name, mesh in old_hardware():
        add("lid" if name in ("Handle pin", "Pivot nut") else "fixed", "metal", mesh)
    for _, mesh in pivots():
        add("lid", "metal", mesh)
    for key in ARMS:
        add(key, "latch", installed(key))
    return {
        "parts": rows,
        "arms": ARMS,
        "flex": motion(g["Cradle"])[:, 1].tolist(),
        "hinge": level.AXIS,
        "pivot": AXIS,
        "seam": level.SEAM,
    }


def bundle(data, template=HERE / "viewer.html", destination=HERE / "W1-Latches.html"):
    with TemporaryDirectory() as folder:
        js = Path(folder) / "script.js"
        subprocess.run(
            [
                "esbuild",
                str(HERE / "viewer.js"),
                "--bundle",
                "--minify",
                "--outfile=" + str(js),
            ],
            check=True,
        )
        html = (
            template.read_text()
            .replace("MODEL_DATA", data)
            .replace("VIEWER_CODE", js.read_text())
        )
        destination.write_text(html)


if __name__ == "__main__":
    raw = json.dumps(collect(), separators=(",", ":")).encode()
    bundle(base64.b64encode(gzip.compress(raw, 6, mtime=0)).decode())
