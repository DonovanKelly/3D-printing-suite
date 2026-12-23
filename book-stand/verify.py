"""Check the proposed geometry. These tests do not predict strength or camera quality."""

from itertools import combinations, product
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import Manifold

from model import DEFAULT, INCH, STOPS, assembly, box, geometry


def check_clear(a, b, label):
    intersection = (a ^ b).volume()
    assert intersection < 1e-4, (label, intersection)


def verify():
    parts = assembly()
    glb = trimesh.load(Path(__file__).with_name("stand.glb"), force="scene")
    assert len(parts) == len(glb.geometry)
    for part in parts:
        mesh = geometry(part)
        if part.group != "base":
            mesh.apply_translation([0, DEFAULT * INCH, 0])
        exported = glb.geometry[part.name]
        assert exported.is_volume and exported.body_count == 1, part.name
        assert np.allclose(mesh.bounds, exported.bounds * 1000, atol=0.001), part.name
        assert np.isclose(mesh.volume, exported.volume * 1e9, rtol=0.0001), part.name

    # Rigid groups need an internal collision check only once.
    fixed = [p for p in parts if p.group == "base"]
    moving = [p for p in parts if p.group != "base"]
    for group in (fixed, moving):
        for a, b in combinations(group, 2):
            check_clear(a.solid, b.solid, (a.name, b.name))
    assert min(p.solid.bounding_box()[1] for p in fixed) == 0
    assert sum(p.solid.bounding_box()[1] == 0 for p in fixed) == 4

    # At the example setting, check the complete 4:3 frame down to the table.
    height = DEFAULT * INCH
    w = height * 16 / 24
    d = w * 3 / 4
    frame = Manifold.hull_points([*product((-w, w), (0,), (-d, d)), (0, height, 0)])
    for p in parts:
        y = 0 if p.group == "base" else height
        check_clear(p.solid.translate((0, y, 0)), frame, ("example frame", p.name))

    half_x, half_z, high = INCH * 9.5, INCH * 6, INCH * 3
    book = box((2 * half_x, high, 2 * half_z), (0, high / 2, 0))
    for p in fixed:
        check_clear(p.solid, book, p.name)
    for stop in STOPS:
        lens = stop * INCH
        # All rays to the largest spread, from table level to the highest page.
        corners = list(product((-half_x, half_x), (0, high), (-half_z, half_z)))
        sight = Manifold.hull_points([*corners, (0, lens, 0)])
        for p in fixed:
            check_clear(p.solid, sight, (stop, p.name))
        for p in moving:
            solid = p.solid.translate((0, lens, 0))
            check_clear(solid, book, (stop, p.name))
            check_clear(solid, sight, (stop, p.name))
            for other in fixed:
                check_clear(solid, other.solid, (stop, p.name, other.name))

    # Off the stops, withdraw the pin and loosen the screw before sliding.
    post = next(p.solid for p in fixed if p.name == "post")
    for p in moving:
        if p.name in ("height pin", "pin handle", "adjuster shaft"):
            continue
        check_clear(p.solid.translate((0, 16.5 * INCH, 0)), post, p.name)
    print(
        f"{len(parts)} closed components. All {len(STOPS)} stops clear the post, book and lens paths."
    )


if __name__ == "__main__":
    verify()
