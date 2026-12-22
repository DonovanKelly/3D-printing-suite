"""Lid rail fit trial for the original W1 latch, mm. No change to the other four parts."""

import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import design

NAME = "W1-Rail-Fit"
RAIL = "06-Upper-Rail"
LID = "03-Lid-Rail-Fit"


def model():
    c = design.build()
    # Keep the production model unchanged. Edit the one YZ sketch on the lid.
    index = next(i for i, s in enumerate(c.steps) if s["params"].get("name") == "Locking rail outline")
    assert c.steps[index + 3]["params"]["name"] == "Locking rail"
    c.steps[index + 1]["params"]["points"] = [
        [f"-Rad-({t})", f"Split+({h})"]
        for t, h in [(2.6, 0.65), (6.9, 0.65), (6.9, 9.05), (5.45, 9.05), (5.45, 5.65), (2.6, 5.65)]
    ]
    tail = c.steps[index + 4 :]
    c.steps = c.steps[: index + 4]
    # Lead in only at the end which meets the fixed parking rail.
    # The seated hook ends at X=-2.6, entirely on the straight stretch.
    for label, z, coords in [
        ("Front entry", 0, [(-1.9, 6.9), (0.1, 6.5), (0.1, 8), (-1.9, 8)]),
        ("Hook entry", 5.65, [(-1.9, 5.45), (0.1, 5.81), (0.1, 4), (-1.9, 4)]),
    ]:
        c.draw(label + " outline", "XY", f"Split+{z}")
        c.line(*[[x, f"-Rad-({t})"] for x, t in coords], closed=True)
        c.extrude(label, 10, "Lid", "cut")
    c.draw("Top entry outline", "XZ", "-Rad-8")
    c.line(
        *[[x, f"-Split-({h})"] for x, h in [(-1.9, 9.05), (0.1, 8.41), (0.1, 10), (-1.9, 10)]],
        closed=True,
    )
    c.extrude("Top entry", 4.3, "Lid", "cut")
    for step in tail:
        if step["command"] == "browser.visibility":
            step["params"]["items"] = c.sketches
    c.steps.extend(tail)
    return c


def plate(path, name, mesh):
    assert mesh.body_count == 1 and mesh.is_volume
    center = mesh.bounds.mean(axis=0)
    mesh.apply_translation([128 - center[0], 128 - center[1], -mesh.bounds[0, 2]])
    scene = tm.Scene()
    scene.add_geometry(mesh, geom_name=name, node_name=name)
    scene.export(path.with_suffix(".3mf"))
    mesh.export(path.with_suffix(".stl"))
    print(name, mesh.extents.round(3), mesh.volume, flush=True)


def main():
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp)
        dest = folder / NAME
        c = model()
        res = c.run("--results")
        assert res[-3]["all_set"]
        chk = res[-1]
        print("Contacts", chk["count"], flush=True)
        assert (
            chk["checked"] == 5
            and chk["count"] == 0
            and not any(chk[k] for k in ("unchecked", "budget_exceeded", "truncated"))
        )
        c.add(
            "file.export",
            path=str(folder / (LID + ".3mf")),
            bodies=["Lid"],
            lay_on_print_faces=True,
            chord=0.03,
            curved_faces="chord",
            flat_faces="compact",
        )
        data = c.run(
            "--save",
            str(dest) + ".sc",
            "--out",
            str(dest) + ".step",
            "--out",
            str(dest) + ".3mf",
            "--chord",
            ".03",
            "--curved-faces",
            "chord",
            "--flat-faces",
            "compact",
        )
        assert len(data["bodies"]) == 5 and all(b["closed"] for b in data["bodies"])
        model_lid = tm.load_scene(dest.with_suffix(".3mf")).geometry["Lid"]
        # Same crop, foot and printing orientation as the top half of the 00 sample.
        slab = tm.creation.box([60, 28, 35]).apply_translation([0, -65, 67.5])
        foot = tm.creation.box([60, 12, 2]).apply_translation([0, -55, 84])
        test = model_lid.intersection(slab, engine="manifold").union(foot, engine="manifold")
        test.apply_transform(tm.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        plate(folder / RAIL, "Upper rail only", test)
        plate(folder / LID, "Lid", tm.load(folder / (LID + ".3mf"), force="mesh"))
        for p in folder.iterdir():
            if p.is_file():
                p.replace(HERE / p.name)


if __name__ == "__main__":
    main()
