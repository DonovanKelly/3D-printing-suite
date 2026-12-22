"""Compare the reduced models with CAD and check convergence of the results."""

import json
import sys
from pathlib import Path

import numpy as np
import trimesh as tm
from scipy.spatial import ConvexHull
from trimesh.transformations import rotation_matrix as rotate
from trimesh.transformations import translation_matrix as shift

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import nested
from verify_twin import hardware, scene, turn


def outline(mesh):
    yz = mesh.vertices[:, 1:]
    return yz[ConvexHull(yz).vertices]


def check_opening(d, lower, upper):
    # Compare contact-point heights against every extreme of both CAD bodies.
    # A second check on the support forces catches transient airborne poses.
    for start in ("release", "supported"):
        for trials in d[start]:
            for test, load in zip(trials, d["carry"], strict=True):
                trace = np.asarray(test["trace"])
                a, b = np.radians(trace[:, 1:3].T)
                assert a.max() <= np.radians(185)
                assert test["outcome"] == "both supported"
                assert np.allclose(trace[-8:, 5:9].sum(axis=1), load["load"], atol=0.01)
                dz = trace[:, 4] - 1
                y, z = lower.T
                base_z = dz + (np.outer(np.cos(b), z) - np.outer(np.sin(b), y)).min(axis=1)
                y, z = upper.T
                pivot = dz - 67.4 * np.sin(b) + 68 * np.cos(b)
                lid_z = pivot + (
                    np.outer(np.cos(a + b), z - 68) - np.outer(np.sin(a + b), y - 67.4)
                ).min(axis=1)
                assert np.allclose(base_z, trace[:, 9:11].min(axis=1), atol=0.003)
                # In the initial pose the hinge knuckle sits just below
                # the crown, over 60 mm off the table. Verify that the two
                # crown points cover the full CAD envelope near the table.
                near = lid_z < 10.0
                assert near.any()
                assert np.allclose(lid_z[near], trace[near, 11:13].min(axis=1), atol=0.003)
                if start == "supported":
                    assert test["firstContact"] == 0
                    assert test["frontPeak"] < 0.1
                else:
                    assert 0 < test["firstContact"] < 0.3
            print(start, "empty peak rise", trials[0]["frontPeak"], "mm, both supported at end")


def audit():
    data = json.loads((HERE / "results.json").read_text())
    p = tm.load_scene(ROOT / (nested.NAME + ".3mf")).geometry
    hardware_parts = list(hardware(inset=0.7, drop=0.8))
    lower = [p["Cradle"]] + [m for k, m in hardware_parts if k in ("Pin", "Hinge nut")]
    latch = [p["Slide"], p["Clamp"]] + [m for k, m in hardware_parts if k.startswith("Slide")]
    fixed = scene(*lower, tm.util.concatenate(latch).apply_translation([27.2, 0, 0]))
    top = tm.util.concatenate(
        [p["Lid"], p["Handle"]] + [m for k, m in hardware_parts if k in ("Handle pin", "Pivot nut")]
    )
    moving = scene(top)
    for folder in (ROOT.parent.parent, ROOT.parent.parent / "v4"):
        m = tm.load_mesh(folder / "Zomee-W1.3mf")
        pair = scene(
            *[
                m.copy().apply_transform(shift([i * 3.3, 0, 3]) @ rotate(i * np.pi / 2, [0, 0, 1]))
                for i in (-1, 1)
            ]
        )
        for a in np.arange(118, 185.01, 0.1):
            moving.set_transform("0", turn(a, 0.7))
            assert not fixed.in_collision_other(moving), a
            assert not pair.in_collision_other(moving), a
        print(folder.name, "opening past 118 through 185 clear of hardware and pumps")
    for profile, d in data.items():
        for k, values in d["convergence"].items():
            assert np.isclose(*values, rtol=0.025, atol=1e-4), (k, values)
        assert d["hingesOnly"]["yaw"] > d["twist"][0]["yaw"] > d["twist"][1]["yaw"] > 0
        assert d["balance"][0]["onset"] < 108
        check_opening(d, outline(tm.util.concatenate(lower + latch)), outline(top))
        for seat in d["seat"]:
            hits = []
            for t, x, y, yaw, pitch, _ in seat["trace"]:
                if pitch == 0:
                    continue
                mat = (
                    shift([x, y, 0])
                    @ rotate(np.radians(yaw), [0, 0, 1], seat["center"])
                    @ turn(pitch, 0.7)
                )
                moving.set_transform("0", mat)
                if fixed.in_collision_other(moving):
                    hits.append(pitch)
            print(
                profile,
                seat["trace"][0][1],
                len(hits),
                "contact samples",
                (min(hits), max(hits)) if hits else "",
            )
            # Force-driven compliant contact can pass through the CAD skin
            # by a few hundredths of a millimeter. Check final seating.
            assert not hits or seat["penetration"] > 0
            _, x, y, yaw, _, _ = seat["trace"][-1]
            mat = shift([x, y, 0.01]) @ rotate(np.radians(yaw), [0, 0, 1], seat["center"])
            moving.set_transform("0", mat)
            assert not fixed.in_collision_other(moving), (profile, x, y, yaw)
            if seat["trace"][0][1] == 0:
                assert not hits, hits
        assert len(d["release"]) == 2 and len(d["balance"]) == 3
        assert not any(test["crossed"] for r in d["latch"] for test in r)
        print(profile, "weak spring crest", d["softLatch"]["crossed"])


if __name__ == "__main__":
    audit()
