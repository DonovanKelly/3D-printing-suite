"""Verify the curved pockets and assemble a local viewer from W1 Level geometry."""

import base64
import gzip
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import trimesh as tm
from artwork import HERE, NAMES
from engrave import DEPTH, lid


def verify(stock, mesh, region):
    # Inspect every floor triangle. Measure depth along the milling axis
    # and the remaining distance to the inner surface along the facet normal.
    thickness = []
    floor = region == 2
    for pos, n in zip(mesh.triangles_center[floor], mesh.face_normals[floor], strict=True):
        x, y, z = pos
        outside = stock.ray_cast((x, 85, z), (x, 0, z))[0].position
        assert abs(outside[1] - y - DEPTH) < 0.0001
        hit = stock.ray_cast(pos, pos - n * 20)[0]
        thickness.append(np.linalg.norm(pos - hit.position))
    print(len(thickness), "floor samples, minimum thickness", min(thickness), flush=True)
    assert min(thickness) > 1.4


def pack(a, dtype):
    return base64.b64encode(np.ascontiguousarray(a, dtype=dtype).tobytes()).decode()


def level_parts():
    case = (HERE.parent / "W1-Preview.html").read_text()
    data = re.search(r'id="data">([^<]+)', case)[1]
    rows = json.loads(gzip.decompress(base64.b64decode(data)))
    rows = [
        r
        for r in rows
        if r[0] not in ("Left", "Right", "Lid") and not r[0].startswith(("Cut ", "Rim "))
    ]
    assert any(r[0] == "Cradle" for r in rows)
    return rows


def collect(cache):
    rows = level_parts()
    stock, _ = lid()
    for key in NAMES:
        data = np.load(cache / (key + ".npz"))
        mesh = tm.Trimesh(data["points"], data["faces"], process=False)
        region = data["region"]
        print(key, flush=True)
        verify(stock, mesh, region)
        add_shell(rows, key, mesh, region)
    save_rows(cache, rows)


def add_shell(rows, key, mesh, region):
    for i, kind in enumerate(["shell", "wall", "floor"]):
        piece = mesh.submesh([region == i], append=True, repair=False)
        s = tm.graph.smooth_shade(piece, angle=np.radians(34))
        rows.append(
            [
                key,
                kind,
                pack(s.vertices, "<f4"),
                pack(s.vertex_normals, "<f4"),
                pack(s.faces, "<u4"),
            ]
        )


def save_rows(cache, rows):
    data = base64.b64encode(
        gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 6, mtime=0)
    )
    (cache / "model.txt").write_bytes(data)


def bundle(cache, folder=HERE, filename="W1-Engravings.html"):
    subprocess.run(
        [
            "esbuild",
            str(folder / "viewer.js"),
            "--bundle",
            "--minify",
            "--outfile=" + str(cache / "code.js"),
        ],
        check=True,
    )
    html = (folder / "viewer.html").read_text()
    html = html.replace("MODEL_DATA", (cache / "model.txt").read_text()).replace(
        "VIEWER_CODE", (cache / "code.js").read_text()
    )
    (folder / filename).write_text(html)


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    if "--bundle-only" not in sys.argv:
        collect(cache)
    if "--data-only" not in sys.argv:
        bundle(cache)
