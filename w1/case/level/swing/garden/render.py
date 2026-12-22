"""Show both shells from the final print project with the paddle motion model."""

import base64
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import trimesh as tm

from garden_paddle import HERE, SWING
from verify_garden import printed_shells

sys.path.insert(0, str(SWING))
from preview import bundle, collect, packed


def viewer(cache):
    data = collect()
    data["arms"] = {"Paddle": data["arms"]["Paddle"]}
    parts = [row for row in data["parts"] if row[0] not in ("Short", "Loop") and row[1] != "shell"]
    for name, mesh, region in printed_shells(cache):
        for i, kind in enumerate(("shell", "wall", "floor")):
            sub = mesh.submesh([region == i], append=True, repair=False)
            smooth = tm.graph.smooth_shade(sub, angle=np.radians(34))
            parts.append(
                [
                    "lid" if name == "Lid" else "fixed",
                    kind,
                    packed(smooth.vertices, "<f4"),
                    packed(smooth.vertex_normals, "<f4"),
                    packed(smooth.faces, "<u4"),
                ]
            )
    data["parts"] = parts
    raw = json.dumps(data, separators=(",", ":")).encode()
    bundle(
        base64.b64encode(gzip.compress(raw, 6, mtime=0)).decode(),
        HERE / "viewer.html",
        HERE / "W1-Garden-Paddle.html",
    )


if __name__ == "__main__":
    viewer(Path(sys.argv[1]))
