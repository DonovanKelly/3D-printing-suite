"""Check the Level revision on the table with the same two Chrono hinge models."""

import json
import sys
from pathlib import Path

import trimesh as tm
from scipy.spatial import ConvexHull

from level import AXIS, HERE, NAME, nested
from verify_level import fasteners

sys.path.insert(0, str(nested.HERE / "chrono"))
import inputs
import simulate


def setup(folder):
    parts = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    hardware = []
    for key, mesh in fasteners():
        group = (
            "lid"
            if key in ("Handle pin", "Pivot nut")
            else ("latch" if key.startswith("Slide ") else "base")
        )
        hardware.append([group, inputs.part(mesh, mesh.volume * 0.00785)])
    base = parts["Cradle"].vertices
    cap = tm.util.concatenate([parts["Lid"], parts["Handle"]]).vertices[:, 1:]
    return {
        "axis": AXIS,
        "profiles": {"standard": inputs.sliced(folder, parts)},
        "hardware": hardware,
        "foot": float(base[base[:, 2] < 1.001, 1].max()),
        "silhouette": cap[ConvexHull(cap).vertices].round(5).tolist(),
    }


def check(data):
    case = simulate.components("standard", data)
    first = simulate.first_contact(data)
    assert abs(first - 180) < 0.001
    print("First contact", first, "assembled grams", sum(q[0] for q in case.values()))
    for drag in (0.008, 0.04):
        for angle in (first, 108):
            for count in (0, 2):
                run = simulate.release(case, count, drag, start=angle, data=data)
                end = run["trace"][-1]
                print(
                    "Start",
                    angle,
                    "drag",
                    drag,
                    "pumps",
                    count,
                    "peak",
                    run["frontPeak"],
                    "end",
                    end,
                )
                assert run["outcome"] == "both supported"
                assert abs(end[1] - 180) < 0.15 and abs(end[2]) < 0.1
                assert min(end[5:9]) > 0 and max(end[9:]) < 0.1
                if angle == first:
                    assert run["frontPeak"] < 0.1


if __name__ == "__main__":
    file = HERE / "mass.json"
    if len(sys.argv) > 1:
        file.write_text(json.dumps(setup(Path(sys.argv[1])), indent=2) + "\n")
    check(json.loads(file.read_text()))
