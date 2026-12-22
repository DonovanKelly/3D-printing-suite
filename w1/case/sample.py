"""Make the first plate from the actual hardware interfaces in the 3MF.

Reuse the handle, ribbed slide and rear clamp. The roof and hinge samples
are sacrificial. Sizes and transforms in mm for the nominal case.
"""

from pathlib import Path

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent


def section(shell, lid):
    # Keep the latch and catch and both hinge halves at full spacing.
    z, direction = (96, -1) if lid else (40, 1)
    box = tm.creation.box([35.8, 160, 45]).apply_translation([0, 0, z + direction * 22.5])
    front = tm.creation.box([60, 32, 45]).apply_translation([0, -66, z + direction * 22.5])
    ends = shell.intersection(box.union(front, engine="manifold"), engine="manifold")
    rails = [
        tm.creation.box([5, 122, 2]).apply_translation([x, 0, z + direction]) for x in (-15.4, 15.4)
    ]
    return tm.boolean.union([ends, *rails], engine="manifold")


def main(latch_only=False):
    model = tm.load_scene(HERE / "W1-Case.3mf").geometry
    plate = tm.Scene()
    bounds = []

    def place(label, sample, x, y, flip=False):
        if flip:
            sample.apply_transform(tm.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        assert sample.is_volume and sample.body_count == 1, label
        cx, cy, _ = sample.bounds.mean(axis=0)
        sample.apply_translation([x - cx, y - cy, -sample.bounds[0, 2]])
        low, high = sample.bounds[:, :2]
        assert low.min() > 6 and high.max() < 250
        for a, b in bounds:
            assert np.any(high + 4 < a) or np.any(b + 4 < low), label
        bounds.append((low, high))
        plate.add_geometry(sample, node_name=label, geom_name=label)

    if latch_only:
        # Quick check of just the two rails. Flat feet let these stand
        # independently so neither the full lid nor a hinge is needed.
        for body, z, k, y in [("Cradle", 45, 1, 101), ("Lid", 85, -1, 131)]:
            slab = tm.creation.box([60, 28, 35]).apply_translation([0, -65, z + 17.5 * k])
            wall = model[body].intersection(slab, engine="manifold")
            foot = tm.creation.box([60, 12, 2]).apply_translation([0, -55, z + k])
            test = wall.union(foot, engine="manifold")
            place(body + " rail", test, 128, y, k < 0)
        for part, x in [("Slide", 111), ("Clamp", 154)]:
            place(part, tm.load(HERE / "parts" / f"{part}.3mf", force="mesh"), x, 159)
        plate.export(HERE / "parts" / "Slide-test.3mf")
        return

    place("Hinge base test", section(model["Cradle"], False), 38, 111)
    place("Hinge lid test", section(model["Lid"], True), 105, 111, True)
    # Include the whole folding path, nut feeds and driver openings.
    # Omit the unneeded middle for a smaller hardware test.
    top = tm.creation.box([134, 68, 20]).apply_translation([0, -14, 137.4])
    void = tm.creation.box([53, 36, 28]).apply_translation([0, -5.5, 138])
    ring = model["Lid"].intersection(top, engine="manifold").difference(void, engine="manifold")
    ring.apply_transform(tm.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]))
    place("Recess test", ring, 185, 111, True)
    for part, x, y in [
        ("Handle", 78, 220),
        ("Slide", 158, 220),
        ("Clamp", 202, 220),
    ]:
        place(part, tm.load(HERE / "parts" / f"{part}.3mf", force="mesh"), x, y)
    plate.export(HERE / "parts" / "Handle-and-test.3mf")


if __name__ == "__main__":
    main()
    main(latch_only=True)
