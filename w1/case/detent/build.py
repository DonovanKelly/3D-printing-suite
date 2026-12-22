"""Add a spring to just the W1 clamp. Units are mm in the case coordinate system."""

import sys
import tempfile
from math import hypot
from pathlib import Path

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import design

CAM_X, CAM_T, CAM_R = -30.8, 9.25, 1.1
ROOT, BACK, FRONT = -8.55, 11.8, 13.65
FLOOR, TOP = 45.6, 49.8
NAME = "W1-Detent"
PART = "Detent-clamp"


def detent(c):
    # Work in plan. t is positive toward the person looking at the latch.
    def p(x, t):
        return [round(x, 7), f"-Rad-({t:.7f})"]

    def tangent(m):
        return CAM_X + CAM_R * m / hypot(1, m), CAM_T + CAM_R - CAM_R / hypot(1, m)

    left, right = tangent(-0.66), tangent(0.94)
    # Both flanks run tangent to a round nose. Lower slope on the closing side.
    first = (-34.10, left[1] + (left[0] + 34.10) * 0.66)
    last = (-27.6513964, BACK)

    def start():
        c.line(p(*first), p(*left))
        c.arc(p(*left), p(CAM_X, CAM_T), p(*right))
        c.line(p(*right), p(*last))

    def end():
        c.arc(p(-33.55, FRONT), p(-34.2571068, FRONT - 0.2928932), p(-34.55, FRONT - 1))
        c.line(p(-34.55, FRONT - 1), p(-34.55, 12.10))
        c.arc(p(-34.55, 12.10), p(-34.43, 11.625), p(*first))

    # Overlap the original body before the existing groove and nut cuts.
    c.add(
        "solid.box",
        name="Clamp foot",
        operation="join",
        targets=["Clamp"],
        corner=[-24.6, "-Rad-7.3", FLOOR],
        length=22,
        width=5.05,
        height=5.4,
    )
    c.draw("Spring plan", "XY", FLOOR)
    start()
    c.line(p(*last), p(ROOT, BACK))
    # R2.25 return inside the spring root. Keep the slot completely open.
    c.arc(p(ROOT, BACK), p(ROOT + 2.25, 9.55), p(ROOT, 7.3))
    c.line(p(ROOT, 7.3), p(-10, 7.3), p(-10, 5), p(-2.6, 5), p(-2.6, FRONT - 1.65))
    c.arc(p(-2.6, FRONT - 1.65), p(-3.0832738, FRONT - 0.4832738), p(-4.25, FRONT))
    c.line(p(-4.25, FRONT), p(-33.55, FRONT))
    end()
    c.extrude("Leaf spring", TOP - FLOOR, "Clamp")
    # A raised shoe contacts the straight section of the existing left end stop.
    c.draw("Cam plan", "XY", TOP - 0.4)
    start()
    c.line(p(*last), p(-26.6, BACK), p(-26.6, FRONT), p(-33.55, FRONT))
    end()
    c.extrude("Cam toe", 6.2, "Clamp")
    c.add(
        "solid.fillet", body="Clamp", name="Round top of toe", radius=1.05, edges=[[-26.6, -74.2, 55.6]]
    )
    c.add("solid.fillet", body="Clamp", name="Toe root", radius=0.85, edges=[[-26.6, -74.2, TOP]])


def case():
    c = design.build()
    i = next(j for j, a in enumerate(c.steps) if a["params"].get("name") == "Alignment groove")
    tail = c.steps[i:]
    c.steps = c.steps[:i]
    detent(c)
    for a in tail:
        if a["command"] == "body.print_face" and a["params"]["body"] == "Clamp":
            a["params"]["point"] = [-19, -66, FLOOR]
        if a["command"] == "browser.visibility":
            a["params"]["items"] = c.sketches
    c.steps.extend(tail)
    return c


def main():
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        folder = Path(d)
        model = folder / NAME
        c = case()
        answers = c.run("--results")
        print(answers[-3], answers[-1], flush=True)
        assert answers[-3]["all_set"]
        checks = answers[-1]
        assert checks["checked"] == 5 and not checks["count"]
        assert not any(checks[k] for k in ("truncated", "unchecked", "budget_exceeded"))
        c.add(
            "file.export",
            path=str(folder / (PART + ".3mf")),
            bodies=["Clamp"],
            lay_on_print_faces=True,
            chord=0.02,
            curved_faces="chord",
            flat_faces="compact",
        )
        data = c.run(
            "--save",
            str(model) + ".sc",
            "--out",
            str(model) + ".step",
            "--out",
            str(model) + ".3mf",
            "--chord",
            ".03",
            "--curved-faces",
            "chord",
            "--flat-faces",
            "compact",
        )
        assert len(data["bodies"]) == 5 and all(b["closed"] for b in data["bodies"])
        clamp = tm.load(folder / (PART + ".3mf"), force="mesh")
        print("Printed clamp", clamp.bounds, clamp.volume)
        assert clamp.is_volume and clamp.body_count == 1 and abs(clamp.bounds[0, 2]) < 1e-4
        assert np.allclose(sorted(clamp.extents), [11.4, 15.9, 31.95], atol=0.02)
        q = clamp.bounds.mean(axis=0)
        clamp.apply_translation([128 - q[0], 128 - q[1], 0])
        clamp.export(folder / (PART + ".stl"))
        plate = tm.Scene()
        plate.add_geometry(clamp, geom_name="Detent clamp", node_name="Detent clamp")
        plate.export(folder / (PART + ".3mf"))
        for path in folder.iterdir():
            if path.is_file():
                path.replace(HERE / path.name)


if __name__ == "__main__":
    main()
