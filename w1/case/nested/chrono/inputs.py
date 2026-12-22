"""Derive mass properties from Bambu toolpaths, plus geometry for reduced models."""

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import nested
from verify_twin import hardware, lift, ramp, scene, turn


def paths(folder, plate):
    # Weigh each model extrusion by its commanded length. Arc midpoints are
    # approximated with short chords. Ignore startup, purge and support paths.
    value = re.compile(r"([XYEIJ])(-?[0-9.]+)")
    x = y = z = height = 0.0
    obj = None
    active = False
    layer = False
    for line in (folder / f"plate_{plate}.gcode").open():
        if line.startswith("; Z_HEIGHT: "):
            z = float(line.split()[-1])
            layer = True
        elif line.startswith("; LAYER_HEIGHT: "):
            height = float(line.split()[-1])
        elif line.startswith("; OBJECT_ID: "):
            obj = int(line.split()[-1])
        elif line.startswith("; FEATURE: "):
            active = (
                not line[11:].lower().startswith(("custom", "support", "skirt", "brim", "prime"))
            )
        elif (
            layer
            and line.startswith(("G1 ", "G2 ", "G3 ", "G0 "))
            and (" X" in line or " Y" in line)
        ):
            v = dict(value.findall(line.split(";")[0]))
            x0, y0 = x, y
            x, y = float(v.get("X", x)), float(v.get("Y", y))
            e = float(v.get("E", 0))
            if not active or not obj or e <= 0:
                continue
            mass = e * math.pi * 0.875**2 * 0.00126
            if line[1] in "23" and "I" in v:
                i, j = float(v["I"]), float(v.get("J", 0))
                r = math.hypot(i, j)
                a = math.atan2(-j, -i)
                b = math.atan2(y - y0 - j, x - x0 - i)
                direction = 1 if line[1] == "3" else -1
                da = (direction * (b - a)) % (2 * math.pi) * direction
                n = max(1, math.ceil(abs(da) * r / 1.5))
                for k in range(n):
                    t = a + da * (k + 0.5) / n
                    yield (
                        obj,
                        x0 + i + r * math.cos(t),
                        y0 + j + r * math.sin(t),
                        z - height / 2,
                        mass / n,
                    )
            else:
                yield obj, (x0 + x) / 2, (y0 + y) / 2, z - height / 2, mass


def lump(pts, m):
    center = np.average(pts, weights=m, axis=0)
    second = np.sum(m[:, None] * (pts - center) ** 2, axis=0)
    return {
        "g": round(m.sum(), 5),
        "center": center.round(5).tolist(),
        "inertia": (second.sum() - second).round(3).tolist(),
    }


def part(mesh, mass):
    return {
        "g": round(mass, 5),
        "center": mesh.center_mass.round(5).tolist(),
        "inertia": (np.diag(mesh.moment_inertia) * mass / mesh.volume).round(3).tolist(),
    }


def sliced(folder, parts):
    out = {}
    names = ["Cradle", "Lid", "Handle", "Slide", "Clamp"]
    totals = []
    for plate in range(1, 5):
        raw = np.array(list(paths(folder, plate)))
        totals.append(raw[:, -1].sum())
        for key in np.unique(raw[:, 0]).astype(int):
            name = names[key - 11]
            pts = raw[raw[:, 0] == key, 1:]
            mesh = parts[name]
            if plate < 3:
                # Centered on a 256 mm P1S bed with a 2 mm Y extruder offset.
                pos = pts[:, :3] - [128, 126, mesh.extents[2] / 2]
                if plate == 2:
                    pos *= np.array([1, -1, -1])
                pos += mesh.bounds.mean(0)
                bad = np.any((pos < mesh.bounds[0] - 0.7) | (pos > mesh.bounds[1] + 0.7), axis=1)
                assert not bad.any(), (name, pos.min(0), pos.max(0))
                out[name] = lump(pos, pts[:, 3])
            else:
                out[name] = part(mesh, pts[:, 3].sum())
    assert len(out) == 5 and out["Slide"]["g"] > out["Clamp"]["g"] > 1
    print(folder.name, np.round(totals, 3), out["Lid"], out["Cradle"], flush=True)
    return out


def build(saved, stock):
    parts = tm.load_scene(ROOT / (nested.NAME + ".3mf")).geometry
    profiles = {"saved": sliced(saved, parts), "standard": sliced(stock, parts)}
    cam = ramp(parts["Clamp"].copy().apply_translation([0, -nested.slim.INSET, 0]))
    detent = [
        [round(lift(cam, dx, slack), 5) for dx in np.arange(-0.4, 9.61, 0.02)]
        for slack in (0, 0.2, 0.4)
    ]
    fasteners = list(hardware(inset=nested.slim.INSET, drop=nested.slim.DROP))
    hardware_mass = []
    for k, m in fasteners:
        group = (
            "lid"
            if k in ("Handle pin", "Pivot nut")
            else ("latch" if k.startswith("Slide ") else "base")
        )
        hardware_mass.append([group, part(m, m.volume * 0.00785)])
    cradle = parts["Cradle"]
    foot = cradle.vertices[cradle.vertices[:, 2] < 1.001, 1].max()
    fixed = scene(
        cradle,
        parts["Slide"].copy().apply_translation([27.2, 0, 0]),
        parts["Clamp"].copy().apply_translation([27.2, 0, 0]),
    )
    cap = tm.util.concatenate([parts["Lid"], parts["Handle"]])
    # Find where a level table or the cradle first interrupts free opening.
    moving = scene(cap)
    for angle in np.arange(118, 181, 0.1):
        transform = turn(angle, nested.slim.INSET)
        moving.set_transform("0", transform)
        if fixed.in_collision_other(moving):
            limit = "cradle"
            break
        if (cap.vertices @ transform[2, :3] + transform[2, 3]).min() <= 1:
            limit = "table"
            break
    print("Opening limit", limit, angle, "Cam lift peaks", np.max(detent, axis=1))
    from scipy.spatial import ConvexHull

    yz = cap.vertices[:, 1:]
    silhouette = yz[ConvexHull(yz).vertices].round(5).tolist()
    data = {
        "silhouette": silhouette,
        "profiles": profiles,
        "hardware": hardware_mass,
        "foot": foot,
        "cam": detent,
        "stop": round(angle - 0.1, 1),
        "stopBody": limit,
    }
    (HERE / "inputs.json").write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
