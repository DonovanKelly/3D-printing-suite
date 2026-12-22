"""Pack both engraved shells with the existing closed-case hardware."""

import sys
from pathlib import Path

import numpy as np
import trimesh as tm

from garden import ROOT

# Shared Level artwork and preview helpers live beside the original lid designs.
sys.path.insert(0, str(ROOT.parent))
from preview import add_shell, bundle, level_parts, save_rows


def collect(cache):
    rows = [r for r in level_parts() if r[0] != "Cradle"]
    for name in ["Lid", "Cradle"]:
        a = np.load(cache / (name + ".npz"))
        mesh = tm.Trimesh(a["points"], a["faces"], process=False)
        print(name, len(mesh.faces), flush=True)
        add_shell(rows, name, mesh, a["region"])
    save_rows(cache, rows)


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    if "--bundle-only" not in sys.argv:
        collect(cache)
    if "--data-only" not in sys.argv:
        bundle(cache, ROOT, "W1-Garden.html")
