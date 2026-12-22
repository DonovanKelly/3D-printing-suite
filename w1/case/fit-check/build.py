"""Make the two-piece fit check directly from the sliding-latch case, in mm."""

from pathlib import Path

import numpy as np
import shapely as sh
import trimesh as tm
from trimesh.collision import CollisionManager
from trimesh.transformations import rotation_matrix, translation_matrix

HERE = Path(__file__).resolve().parent
CASE = HERE.parent
FLOOR, SEAM, SIDE = 3.0, 68.0, 77.0
BAND, THICK = 7.2, 1.8


def slab(shape, height):
    return tm.creation.extrude_polygon(shape, height, engine="manifold")


def cuboid(low, high):
    return tm.creation.box(bounds=[low, high])


def arch(lid):
    # Pick just the inner skin on the right and mirror it. Keep the
    # legs straight below the seam so they clear the cups on the way down.
    paths = lid.section([0, 1, 0], [0, 0.01, 0]).discrete
    loop = max(paths, key=len)[:-1, [0, 2]]
    start = np.linalg.norm(loop - [SIDE, SEAM], axis=1).argmin()
    loop = np.roll(loop, -start, axis=0)
    if loop[1, 0] > loop[-1, 0]:
        loop = loop[np.r_[0, len(loop) - 1 : 0 : -1]]
    end = np.linalg.norm(loop - [1.55, 135.0], axis=1).argmin()
    skin = sh.LineString(loop[: end + 1]).simplify(0.015)
    assert np.allclose(skin.bounds, [1.55, SEAM, SIDE, 135], atol=0.01)
    right = [(SIDE, -10), *skin.coords, (0, 135)]
    opening = sh.Polygon(right + [(-x, z) for x, z in right[-2::-1]])
    band = opening.buffer(BAND).difference(opening).intersection(sh.box(-90, FLOOR, 90, 150))
    # Copy the rounded nose and sides of the upper divider from the same section.
    center = sh.Polygon(loop).intersection(sh.box(-2, 98, 2, 136))
    shape = band.union(center).simplify(0.004)
    assert shape.is_valid and shape.geom_type == "Polygon"
    return (
        slab(shape, THICK)
        .apply_transform(rotation_matrix(np.pi / 2, [1, 0, 0]))
        .apply_translation([0, THICK / 2, 0])
    )


def stand(cradle):
    # Preserve the exact middle 30 mm of each foot rest and the center guide.
    crop = cuboid([-55.56, -15, 2.65], [55.56, 15, 28])
    supports = cradle.intersection(crop, engine="manifold")
    plate = sh.box(-84, -14, 84, 14).buffer(3.2)
    parts = [slab(plate, 1.2).apply_translation([0, 0, FLOOR - 1.2]), supports]
    # The gaps between the short cheeks and outer stops show the bottom of each leg.
    for side in [-1, 1]:
        for y in [-2.45, 2.45]:
            parts.append(tm.creation.box([3.8, 2.4, 6.4]).apply_translation([side * 78.9, y, 6.0]))
        parts.append(
            tm.creation.box([2.2, 7.3, 6.4]).apply_translation(
                [side * (SIDE + BAND + 0.45 + 1.1), 0, 6.0]
            )
        )
    return tm.boolean.union(parts, engine="manifold")


def pair(model):
    pump = tm.load(model, force="mesh")
    for side in [-1, 1]:
        yield (
            pump.copy()
            .apply_transform(rotation_matrix(side * np.pi / 2, [0, 0, 1]))
            .apply_translation([side * 3.3, 0, FLOOR])
        )


def verify(base, frame):
    for m in [base, frame]:
        assert m.is_volume and m.body_count == 1
        print("Size", m.extents.round(3), "mm, volume", round(m.volume / 1000, 2), "cm³")
    assert frame.intersection(base, engine="manifold").volume < 0.001
    for model in [CASE.parent / "Zomee-W1.3mf", CASE.parent / "v4/Zomee-W1.3mf"]:
        station = CollisionManager()
        for idx, pump in enumerate(pair(model)):
            assert not station.in_collision_single(pump)
            station.add_object(str(idx), pump)
        assert not station.in_collision_single(base)
        print(
            model.parent.name,
            "minimum nominal arch gap (mm)",
            round(station.min_distance_single(frame), 3),
        )
        station.add_object("Stand", base)
        for dz in np.arange(0.05, 132, 1):
            assert not station.in_collision_single(frame, transform=translation_matrix([0, 0, dz])), dz


def main():
    parts = tm.load_scene(CASE / "W1-Case.3mf").geometry
    base, frame = stand(parts["Cradle"]), arch(parts["Lid"])
    verify(base, frame)
    frame.apply_transform(rotation_matrix(-np.pi / 2, [1, 0, 0]))
    scene = tm.Scene()
    for name, mesh, y in [("Foot rests", base, 48), ("Lid profile", frame, 150)]:
        mesh.apply_translation([128, y, 0] - np.r_[mesh.bounds.mean(0)[:2], mesh.bounds[0, 2]])
        assert mesh.bounds[0, :2].min() > 10 and mesh.bounds[1, :2].max() < 246
        scene.add_geometry(mesh, geom_name=name, node_name=name)
    scene.export(HERE / "Twin-Fit.3mf")


if __name__ == "__main__":
    main()
