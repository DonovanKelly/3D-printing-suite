"""Inspect pocket floors and bed contact in assembly coordinates."""

import sys
from pathlib import Path

import numpy as np
import trimesh as tm

from cut import stock_shell


def check(name, cache, stock=None):
    if stock is None:
        stock, _ = stock_shell(name)
    a = np.load(cache / (name + ".npz"))
    m = tm.Trimesh(a["points"], a["faces"], process=False)
    assert m.is_volume and m.body_count == 1
    normals = m.face_normals
    tri = m.triangles_center
    cut = a["region"] == 2
    cap = cut & (abs(normals[:, 2]) > 0.99999)
    contact = np.all(
        np.abs(m.triangles[:, :, 2] - (1 if name == "Cradle" else 141.7)) < 0.001, axis=1
    )
    print(name, "Bed area", m.area_faces[contact].sum(), flush=True)
    for group in (cap, cut & ~cap):
        thickness = []
        depth = []
        pos = tri[group]
        for p, n in zip(pos, normals[group], strict=True):
            hits = stock.ray_cast(p, p - n * 240)
            outside = stock.ray_cast(p, p + n * 1)
            thickness.append(np.linalg.norm(p - hits[0].position) if hits else -1)
            depth.append(np.linalg.norm(p - outside[0].position) if outside else -1)
        print(
            name,
            len(pos),
            "depth",
            np.round(np.percentile(depth, [0, 25, 50, 75, 100]), 4),
            "min wall",
            min(thickness),
            pos[np.argmin(thickness)],
            "bad",
            sum(np.array(thickness) < 1.4),
            sum(np.array(depth) < 0.16),
            flush=True,
        )
        if min(depth) < 0.16:
            print("shallow", pos[np.argmin(depth)], flush=True)
        assert min(thickness) > 1.4 and min(depth) > 0.16 and max(depth) < 0.43


if __name__ == "__main__":
    for name in sys.argv[2:] or ["Cradle", "Lid"]:
        check(name, Path(sys.argv[1]))
