"""Two light frames keep the hinge spacing and the complete front rail geometry."""

import numpy as np
import trimesh as tm

from twin import BASE, HERE, NAME
from verify_twin import scene, turn


def block(size, center):
    return tm.creation.box(size).apply_translation(center)


def frame(mesh, lid):
    z, sign = (89, -1) if lid else (44, 1)
    # Actual shell sections. The bars stiffen the test, clear the detent and
    # leave the same approach from the front and underneath for the latch.
    cut_z = z + sign * 21
    front = block([63, 30, 42], [0, -64, cut_z])
    rear = block([106, 32, 42], [0, 60, cut_z])
    ends = mesh.intersection(front.union(rear, engine="manifold"), engine="manifold")
    bar_z = z + sign * 1.5
    bars = [block([5.6, 112, 3], [x, 0, bar_z]) for x in (-24, 24)]
    bars += [block([63, 11.5, 3], [0, -55.75, bar_z]), block([106, 14, 3], [0, 53, bar_z])]
    body = tm.boolean.union([ends, *bars], engine="manifold")
    assert body.is_volume and body.body_count == 1
    return body


def parts():
    full = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    bottom, top = frame(full["Cradle"], False), frame(full["Lid"], True)
    fixed = scene(
        bottom,
        full["Slide"].copy().apply_translation([27.2, 0, 0]),
        full["Clamp"].copy().apply_translation([27.2, 0, 0]),
    )
    rotating = scene(top)
    for a in np.arange(0.25, 118.1, 0.25):
        rotating.set_transform("0", turn(a))
        assert not fixed.in_collision_other(rotating), a
    top.apply_transform(tm.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    return [
        ("Cradle frame", bottom, 69, 111),
        ("Lid frame", top, 187, 111),
        ("Captive slide", tm.load_mesh(HERE / "Slide.3mf"), 104, 209),
        ("07 spring clamp", tm.load_mesh(BASE / "detent/Detent-clamp.3mf"), 152, 209),
    ]


if __name__ == "__main__":
    plate = tm.Scene()
    for name, mesh, x, y in parts():
        cx, cy, _ = mesh.bounds.mean(axis=0)
        mesh.apply_translation([x - cx, y - cy, -mesh.bounds[0, 2]])
        print(name, mesh.bounds, mesh.volume)
        plate.add_geometry(mesh, geom_name=name, node_name=name)
    plate.export(HERE / "Hinge-and-latch-test.3mf")
