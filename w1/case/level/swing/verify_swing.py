"""Kinematic checks for the printed latch, including an assumed spring shape."""

from math import pi

import numpy as np
import trimesh as tm
from trimesh.transformations import rotation_matrix as rotate
from trimesh.transformations import translation_matrix as shift

from swing import ARMS, AXIS, BACK, END, FRONT, HERE, NAME, PRIMARY, SEAM, WALL, level

# Importing swing puts the earlier case generators on the module path.
# isort: split
from hardware import nut, screw
from verify_level import fasteners
from verify_twin import scene

PARK = 85


def swing(deg):
    return rotate(-np.radians(deg), [1, 0, 0], AXIS)


def open_case(deg):
    return rotate(-np.radians(deg), [1, 0, 0], level.AXIS)


def installed(key):
    mesh = tm.load_mesh(HERE / (key + ".3mf"))
    assert mesh.is_volume and mesh.body_count == 1 and abs(mesh.bounds[0, 2]) < 0.001
    assert abs(mesh.extents[0] - 24) < 0.001 and abs(mesh.extents[2] - 8.4) < 0.01
    mesh.apply_transform(rotate(-pi / 2, [1, 0, 0]))
    return mesh.apply_translation([0, -WALL - FRONT, SEAM + 15.2 - mesh.bounds[1, 2]])


def pivots(head=6):
    for sign in (-1, 1):
        orient = rotate(-sign * pi / 2, [0, 1, 0])
        seat = (7 - head) / 2 - 0.13
        yield (
            "nut",
            nut().apply_transform(
                shift([sign * 15.475, *AXIS[1:]]) @ orient @ rotate(pi / 6, [0, 0, 1])
            ),
        )
        yield (
            "pin",
            screw(16, head).apply_transform(
                shift([sign * (END - seat), *AXIS[1:]]) @ orient
            ),
        )


def old_hardware():
    for name, mesh in fasteners():
        if not name.startswith("Slide"):
            yield name, mesh


def check_pivots(g, flaps):
    for diameter in (6, 6.72):
        static = scene(g["Lid"], g["Cradle"], *flaps.values())
        metal = scene()
        for i, (name, mesh) in enumerate(pivots(diameter)):
            assert not metal.in_collision_single(mesh)
            metal.add_object(str(i), mesh)
            if name == "pin":
                sign = np.sign(mesh.centroid[0])
                assert 7.5 < 12 - min(abs(mesh.vertices[:, 0])) < 8.1
                direction = np.array([sign, 0, 0])
            else:
                direction = np.array([0, -1, 0])
            moving = scene(mesh)
            for d in np.arange(0, 20.1, 0.25):
                moving.set_transform("0", shift(direction * d))
                assert not static.in_collision_other(moving), (diameter, name, d)
    print("Pivot installation passed with 6.0 and 6.72 mm heads")


def spring(d):
    # A rectangular envelope includes the rounded tip. Approximate a bent
    # cantilever by 40 segments. The button first touches above the free end.
    h = np.linspace(4.8, -15.05, 41)
    q = (4.8 - h) / (4.8 + 15.05)
    x = 4.1 + d * q * q * (3 - q) / 2
    vertices = [
        [a + u, -WALL - t, SEAM + b]
        for a, b in zip(x, h)
        for u, t in [(0, BACK), (0, FRONT), (1.8, FRONT), (1.8, BACK)]
    ]
    faces = []
    for i in range(len(h) - 1):
        for j in range(4):
            a, b = 4 * i + j, 4 * i + (j + 1) % 4
            faces.extend([[a, b, b + 4], [a, b + 4, a + 4]])
    return tm.Trimesh(vertices, faces, process=False)


def motion(cradle):
    # Find the first clear envelope in 0.025 mm increments at each angle.
    fixed = scene(cradle)
    trials = [scene(spring(i * 0.025)) for i in range(65)]

    def blocked(i, a):
        trials[i].set_transform("0", swing(a))
        return fixed.in_collision_other(trials[i])

    result = []
    for a in np.arange(0, 23.01, 0.125):
        lo, hi = -1, len(trials) - 1
        assert not blocked(hi, a), a
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if blocked(mid, a):
                lo = mid
            else:
                hi = mid
        result.append((float(a), hi * 0.025))
    return np.array(result)


def deflect(part, width, d):
    mesh = part.copy()
    x, _, z = mesh.vertices.T
    free = (
        (abs(x) > 4.09) & (abs(x) < 4.11 + width) & (z > SEAM - 15.1) & (z < SEAM + 4.8)
    )
    q = (SEAM + 4.8 - z[free]) / (4.8 + 15.05)
    x[free] += np.sign(x[free]) * d * q * q * (3 - q) / 2
    return mesh


def check_snap(g, flaps):
    keeper = scene(g["Cradle"])
    fixed = scene(g["Lid"], g["Cradle"], *[mesh for _, mesh in pivots()])
    path = motion(g["Cradle"])
    engaged = path[path[:, 1] > 0]
    print(
        "Contact range (deg)",
        engaged[[0, -1], 0],
        "peak tip travel (mm)",
        max(path[:, 1]),
    )
    assert (
        0.9 <= path[:, 1].max() < 1.45
        and 0 < engaged[0, 0] < 3
        and 14 < engaged[-1, 0] < 23
    )
    assert np.all(np.diff(engaged[:, 0]) == 0.125)
    for name, part in flaps.items():
        assert not fixed.in_collision_single(part)
        assert keeper.in_collision_single(part, transform=swing(-1))
        assert keeper.in_collision_single(part, transform=swing(5))
        assert keeper.in_collision_single(part, transform=open_case(0.35))
        assert not keeper.in_collision_single(part, transform=open_case(0.1))
        # Check either extreme of the nominal sideways play at the pivot.
        for dx in (-0.39, 0.39):
            assert not fixed.in_collision_single(part, transform=shift([dx, 0, 0]))
            assert keeper.in_collision_single(
                part, transform=shift([dx, 0, 0]) @ swing(5)
            )
        # FCL checks the exported triangles, including the rigid rails and
        # pull. The separate segmented spring model sets the required bend.
        cache = {}
        for a, d in path:
            if d not in cache:
                mesh = deflect(part, ARMS[name], d + 0.02) if d else part
                cache[d] = scene(mesh)
            obj = cache[d]
            obj.set_transform("0", swing(a))
            assert not fixed.in_collision_other(obj), (name, a, d)
        for a in np.arange(23, 131, 0.5):
            cache[0].set_transform("0", swing(a))
            assert not fixed.in_collision_other(cache[0]), (name, a)
        print(name, "locked lift blocked, release and swing through 130 degrees passed")


def check_case(g, flaps):
    lower = [g["Cradle"]]
    upper = [g["Lid"], g["Handle"], *[mesh for _, mesh in pivots()]]
    for name, mesh in old_hardware():
        (upper if name in ("Pivot nut", "Handle pin") else lower).append(mesh)
    fixed = scene(*lower)
    upper.extend(part.copy().apply_transform(swing(PARK)) for part in flaps.values())
    top = tm.util.concatenate(upper)
    moving = scene(top)
    for a in np.r_[np.arange(0.025, 4, 0.025), np.arange(4, 180.1, 0.5)]:
        moving.set_transform("0", open_case(a))
        assert not fixed.in_collision_other(moving), a
    assert (
        abs(top.copy().apply_transform(open_case(180)).bounds[0, 2] - level.BASE_Z)
        < 0.001
    )
    print("Full opening with the three pulls parked at", PARK, "degrees passed")
    opened = scene(*lower, top.copy().apply_transform(open_case(108)))
    root = HERE.parents[2]
    for version in (root, root / "v4"):
        pump = tm.load_mesh(version / "Zomee-W1.3mf")
        pair = tm.util.concatenate(
            [
                pump.copy().apply_transform(
                    shift([i * 3.3, 0, 3]) @ rotate(i * pi / 2, [0, 0, 1])
                )
                for i in (-1, 1)
            ]
        )
        pumps = scene(pair)
        for dz in range(161):
            pumps.set_transform("0", shift([0, 0, dz]))
            assert not opened.in_collision_other(pumps), dz
        pumps.set_transform("0", np.eye(4))
        clearance = np.inf
        for a in range(181):
            moving.set_transform("0", open_case(a))
            clearance = min(clearance, pumps.min_distance_other(moving))
        print(
            version.name,
            "insertion passed, minimum sampled lid clearance (mm)",
            round(clearance, 3),
        )
        assert clearance > 1.7


if __name__ == "__main__":
    g = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    flaps = {key: installed(key) for key in ARMS}
    for name, m in g.items():
        assert m.is_volume and m.body_count == 1 and m.area_faces.min() > 0, name
        if name in ("Cradle", "Lid"):
            bed = tm.load_mesh(HERE / (name + ".3mf"))
            assert (
                bed.is_volume and bed.body_count == 1 and abs(bed.bounds[0, 2]) < 0.001
            )
            assert np.isclose(m.volume, bed.volume, rtol=4e-5)
    assert np.allclose(g["Latch"].bounds, flaps[PRIMARY].bounds, atol=0.01)
    check_pivots(g, flaps)
    check_snap(g, flaps)
    check_case(g, flaps)
