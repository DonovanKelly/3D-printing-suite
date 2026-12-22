"""Closed rim play, early opening clearance and complete W1 motion checks."""

import numpy as np
import trimesh as tm
from trimesh.transformations import rotation_matrix as rotate
from trimesh.transformations import translation_matrix as shift

from nested import CORNERS, HEIGHT, HERE, MID, NAME, RELIEF, SEAM, TRACK, point, slim


def check_rim(printed=False, directory=HERE, model=NAME, rise=0):
    from verify_twin import scene, turn

    assembly = tm.load_scene(directory / (model + ".3mf"))
    assert np.allclose(assembly.extents, [157.6, 146.85, 140.7], atol=0.03)
    cradle = assembly.geometry["Cradle"]
    lid = assembly.geometry["Lid"]
    if printed:
        # Repeat the fit checks on the separately tessellated print files.
        # Return the upside-down lid to its assembled orientation.
        def align(reference, name):
            mesh = tm.load_mesh(directory / (name + ".3mf"))
            if name == "Lid":
                mesh.apply_transform(rotate(np.pi, [1, 0, 0]))
            return mesh.apply_translation(reference.bounds.mean(axis=0) - mesh.bounds.mean(axis=0))

        cradle = align(cradle, "Cradle")
        lid = align(lid, "Lid")
    # Use the reference hinge frame for all seam-local motion tests.
    for shell in (lid, cradle):
        if rise:
            shell.apply_translation([0, 0, -rise])
    x, y, z = lid.triangles_center.T
    # Isolate the four protrusions. A whole-lid test would count the flat
    # seating faces, hinges and latch as contact at the closed position.
    mask = (z < SEAM - 0.001) & (np.abs(y) < 60) & (abs(x) > 22) & (abs(x) < 52)
    tongues = lid.submesh([mask], append=True, repair=False)
    tips = tongues.split(only_watertight=False, repair=False)
    assert len(tips) == 4
    for label, sx, sy in CORNERS:
        xy = point(sx, sy, TRACK, MID)
        tip = next(m for m in tips if np.linalg.norm(m.centroid[:2] - xy) < 1)
        assert np.allclose(tip.bounds[:, 2], [SEAM - HEIGHT, SEAM], atol=0.01), label
        floor, _, _ = cradle.ray.intersects_location(
            [[*xy, SEAM + 1]], [[0, 0, -1]], multiple_hits=False
        )
        assert len(floor) == 1 and abs(tip.bounds[0, 2] - floor[0, 2] - RELIEF) < 0.01

    fixed = scene(cradle)
    moving = scene(tongues)
    clearances = []
    for a in np.arange(0, 12.01, 0.1):
        moving.set_transform("0", turn(a, slim.INSET))
        clearances.append(fixed.min_distance_other(moving))
    print("Minimum sampled tongue clearance on opening (mm)", round(min(clearances), 3))
    assert min(clearances) > 0.15

    # Independent translation and yaw from the centered position. Also
    # check with a small amount of vertical slack between the two shells.
    for lift in [0, 0.6]:

        def hits(transform, lift=lift):
            return fixed.in_collision_single(tongues, transform=shift([0, 0, lift]) @ transform)

        for angle in np.radians(np.arange(0, 360, 15)):
            direction = np.array([np.cos(angle), np.sin(angle), 0])
            assert not hits(shift(0.12 * direction))
            assert hits(shift(0.25 * direction)), (angle, lift)
        for side in [-1, 1]:
            assert not hits(rotate(np.radians(0.10 * side), [0, 0, 1]))
            assert hits(rotate(np.radians(0.22 * side), [0, 0, 1]))
    print("Rim stops 0.25 mm sideways motion and 0.22° yaw from center at both lifts")


def check_locked(directory=HERE, model=NAME, rise=0):
    """Compare first contact with the slide locked and the hinge pins in place."""
    from verify_twin import hardware, scene

    fixed_parts = [
        m
        for key, m in hardware(inset=slim.INSET, drop=slim.DROP)
        if key not in ("Handle pin", "Pivot nut")
    ]

    def travel(file, offset=0):
        g = tm.load_scene(file).geometry
        if offset:
            for part in g.values():
                part.apply_translation([0, 0, -offset])
        fixed = scene(g["Cradle"], g["Slide"], g["Clamp"], *fixed_parts)
        moving = scene(g["Lid"])

        def first_hit(motion):
            # Separate the flat seating faces by 0.01 mm to distinguish
            # side contact from the two shells simply resting together.
            lo, hi = 0, 65

            def blocked(i):
                moving.set_transform("0", shift([0, 0, 0.01]) @ motion(i / 100))
                return fixed.in_collision_other(moving)

            assert not blocked(lo) and blocked(hi)
            while hi - lo > 1:
                mid = (hi + lo) // 2
                if blocked(mid):
                    hi = mid
                else:
                    lo = mid
            return hi / 100

        values = []
        for sign in (-1, 1):
            values.append(
                [
                    first_hit(lambda a, s=sign: shift([s * a, 0, 0])),
                    first_hit(lambda a, s=sign: shift([0, s * a, 0])),
                    first_hit(lambda a, s=sign: rotate(np.radians(s * a), [0, 0, 1])),
                ]
            )
        print(file.stem, "first contact each way [X mm, Y mm, yaw degrees]", values)
        return np.array(values)

    previous = travel(slim.HERE / (slim.NAME + ".3mf"))
    nested = travel(directory / (model + ".3mf"), rise)
    assert np.all(nested < previous) and np.all(nested <= [0.25, 0.25, 0.22])


if __name__ == "__main__":
    from verify_twin import check

    check_rim()
    check_rim(printed=True)
    check_locked()
    check(HERE, NAME, slim.INSET, slim.DROP)
