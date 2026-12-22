"""Regression checks on the manufactured meshes and nominal fasteners."""

import sys

import numpy as np
import trimesh as tm
from trimesh.transformations import rotation_matrix as rotate
from trimesh.transformations import translation_matrix as shift

from twin import BASE, HERE, NAME, PIN_X

sys.path.insert(0, str(BASE / "detent"))
from detent.check import flexed, lift, ramp, scene
from hardware import GRIP, PIVOT, screw
from hardware import fasteners as previous


def hardware(head=6.0, inset=0, drop=0):
    for name, m in previous(head):
        side = np.sign(m.centroid[0])
        if name == "Hinge nut":
            m.apply_translation([side * (PIN_X - 17.5), 0, 0])
        if name == "Pin":
            seat = (7 - head) / 2 - 0.13
            m = screw(20, head).apply_transform(
                shift([side * (PIN_X - seat), *PIVOT[1:]]) @ rotate(-side * np.pi / 2, [0, 1, 0])
            )
            assert 3.1 < 33.5 - np.min(abs(m.vertices[:, 0])) < 3.7
        if name in ("Pin", "Hinge nut"):
            m.apply_translation([0, -inset, 0])
        elif name.startswith("Slide "):
            m.apply_translation([0, inset, 0])
        else:
            m.apply_translation([0, 0, -drop])
        yield name, m


def turn(angle, inset=0):
    return rotate(-np.radians(angle), [1, 0, 0], np.subtract(PIVOT, [0, inset, 0]))


def check_crown(lid, printed, drop=0):
    # The entire former valley must sit on the plate. Probe the crossbar
    # pocket and front finger scoop separately so neither gets filled in.
    samples = [[x, y, 150] for x in (-15, 0, 15) for y in (-26, 0, 25, 46)]
    samples.extend([[0, -31, 150], [0, -44, 150]])
    xyz, index, _ = lid.ray.intersects_location(
        samples, [[0, 0, -1]] * len(samples), multiple_hits=False
    )
    assert len(index) == len(samples)
    assert np.allclose(
        xyz[np.argsort(index), 2], np.array([142.5] * 12 + [134.2, 127.5]) - drop, atol=0.03
    )
    crown = lid.area_faces[np.all(lid.triangles[:, :, 2] > 142.499 - drop, axis=1)].sum()
    contact = printed.area_faces[np.all(printed.triangles[:, :, 2] < 0.001, axis=1)].sum()
    assert np.isclose(crown, contact, atol=1.0)
    print("Flat crown against bed, contact area (mm²)", round(contact, 1))


def check_hardware(parts, head, inset=0, drop=0):
    case = scene(*parts.values())
    other = scene()
    for index, (name, mesh) in enumerate(hardware(head, inset, drop)):
        sign = np.sign(mesh.centroid[0])
        assert mesh.is_volume and not other.in_collision_single(mesh), name
        other.add_object(str(index), mesh)
        if name in ("Slide nut", "Slide screw"):
            fixed = scene(parts["Slide"], parts["Clamp"])
        else:
            fixed = case
        axis, offset, run = {
            "Pin": ([sign, 0, 0], [0, 0, 0], 22),
            "Hinge nut": ([0, 1, 0], [-sign * 0.02, 0, 0], 12),
            "Pivot nut": ([0, 0, -1], [-sign * 0.02, 0, 0], 30),
            "Handle pin": ([sign, 0, 0], [0, 0, 0], 30),
            "Slide screw": ([0, -1, 0], [0, 0, 0], 12),
            "Slide nut": ([0, 1, 0], [0, 0.02, 0], 12),
        }[name]
        current = scene(mesh)
        for d in np.arange(0, run + 0.01, 0.25):
            current.set_transform("0", shift(np.array(axis) * d + offset))
            assert not fixed.in_collision_other(current), (name, d)
    print("Screw and nut access passed with head diameter", head)


def check_latch(parts, base, top, hardware_parts, inset=0):
    scene_base = scene(base)
    slide, clamp = parts["Slide"], parts["Clamp"]
    nuts = [m for k, m in hardware_parts if k == "Slide nut"]
    jaw = tm.util.concatenate([clamp, *nuts])
    assert not clamp.intersection(slide, engine="manifold").volume > 0.0001
    front = scene(slide.copy().apply_translation([0, -0.02, 0]), base)
    for d in np.linspace(0, 28, 113):
        assert not scene_base.in_collision_single(slide, transform=shift([0, -d, 0]))
        assert not front.in_collision_single(jaw, transform=shift([0, 0, -d]))
    fixed = scene(base, top)
    # Spring functions use the original front wall as their datum.
    nominal = clamp.copy().apply_translation([0, -inset, 0])
    cam = ramp(nominal)
    carriage = tm.util.concatenate(
        [slide] + [m for k, m in hardware_parts if k.startswith("Slide ")]
    )
    for dx in np.linspace(-0.39, 27.59, 281):
        pose = shift([dx, 0, 0])
        pull = lift(cam, dx)
        bent = flexed(nominal, pull + 0.025).apply_translation([0, inset, 0]) if pull else clamp
        assert not fixed.in_collision_single(bent, transform=pose), dx
        assert not fixed.in_collision_single(carriage, transform=pose), dx
        # Lid absent, no upper rail. Lowering by even 0.7 mm hits the keeper.
        assert scene_base.in_collision_single(slide, transform=shift([dx, 0, -0.7])), dx
        assert scene_base.in_collision_single(clamp, transform=shift([dx, -0.6, 0])), dx
    for dx in [-0.6, 27.8]:
        assert scene_base.in_collision_single(slide, transform=shift([dx, 0, 0]))
    assert scene(slide.copy().apply_translation([0, 0, 0.43])).in_collision_single(
        top, transform=turn(0.5, inset)
    )
    print("Jaw installation, travel, stops, lock and downward retention passed")
    return tm.util.concatenate([carriage, clamp]).apply_translation([27.2, 0, 0])


def check(directory=HERE, name=NAME, inset=0, drop=0, rise=0, limit=118):
    parts = tm.load_scene(directory / (name + ".3mf")).geometry
    slim = bool(inset or drop)
    original = HERE / (NAME + ".3mf") if slim else BASE / "detent/W1-Detent.3mf"
    old = tm.load_scene(original).geometry
    assert set(parts) == {"Cradle", "Lid", "Slide", "Clamp", "Handle"}
    for key, mesh in parts.items():
        assert mesh.is_volume and mesh.body_count == 1 and mesh.area_faces.min() > 0
        print(key, "volume (cm³)", round(mesh.volume / 1000, 2))
        if slim and key in ("Clamp", "Handle", "Slide"):
            # Moved parts can be triangulated differently. Compare solid regions.
            offset = [0, 0, -drop] if key == "Handle" else [0, inset, rise]
            reference = old[key].copy().apply_translation(offset)
            overlap = mesh.intersection(reference, engine="manifold")
            assert mesh.volume + reference.volume - 2 * overlap.volume < 0.5, key
        elif key in ("Clamp", "Handle"):
            assert np.array_equal(mesh.vertices, old[key].vertices)
            assert np.array_equal(mesh.faces, old[key].faces)
        if key in ("Cradle", "Lid", "Slide"):
            oriented = tm.load_mesh(directory / (key + ".3mf"))
            assert (
                oriented.is_volume
                and oriented.body_count == 1
                and abs(oriented.bounds[0, 2]) < 1e-4
            )
            # Independent loft tessellations differ by up to 0.0022% in volume.
            tol = 3e-5 if slim and key in ("Cradle", "Lid") else 1e-5
            assert np.isclose(oriented.volume, mesh.volume, rtol=tol)
            assert np.allclose(sorted(oriented.extents), sorted(mesh.extents), atol=0.02)
            if key == "Lid":
                check_crown(mesh, oriented, drop)
    if rise:
        # Keep the bearing and clamp in the reference test frame. The fixed
        # pump seats and the handle then sit lower by the same displacement.
        for mesh in parts.values():
            mesh.apply_translation([0, 0, -rise])
        drop += rise
    for head in (6.0, 6.72):
        check_hardware(parts, head, inset, drop)
    hw = list(hardware(inset=inset, drop=drop))
    base = tm.util.concatenate([parts["Cradle"]] + [m for k, m in hw if k in ("Pin", "Hinge nut")])
    top = tm.util.concatenate(
        [parts["Lid"]] + [m for k, m in hw if k in ("Handle pin", "Pivot nut")]
    )

    parked = check_latch(parts, base, top, hw, inset)
    lid = scene(top)
    grip = parts["Handle"]
    for a in range(91):
        assert not lid.in_collision_single(
            grip, transform=rotate(-np.radians(a), [1, 0, 0], np.subtract(GRIP, [0, 0, drop]))
        )
    fixed = scene(base, parked)
    cap = tm.util.concatenate([top, grip])
    angles = np.r_[np.arange(0.025, 4, 0.025), np.arange(4, limit + 0.1, 0.5)]
    moving = scene(cap)
    for a in angles:
        moving.set_transform("0", turn(a, inset))
        assert not fixed.in_collision_other(moving), a
    print(f"Handle and lid sweep passed through 90° and {limit}°")
    opened = scene(base, parked, cap.copy().apply_transform(turn(108, inset)))
    for folder in (BASE.parent, BASE.parent / "v4"):
        p = tm.load_mesh(folder / "Zomee-W1.3mf")
        pair = tm.util.concatenate(
            [
                p.copy().apply_transform(shift([i * 3.3, 0, 3 - rise]) @ rotate(i * np.pi / 2, [0, 0, 1]))
                for i in (-1, 1)
            ]
        )
        pumps = scene(pair)
        for dz in range(161):
            pumps.set_transform("0", shift([0, 0, dz]))
            assert not opened.in_collision_other(pumps), dz
        pumps.set_transform("0", np.eye(4))
        clearance = np.inf
        for a in range(limit + 1):
            moving.set_transform("0", turn(a, inset))
            clearance = min(clearance, pumps.min_distance_other(moving))
        print(folder.name, "insertion passed, minimum sampled clearance", round(clearance, 3))
        assert clearance >= 1.7


if __name__ == "__main__":
    check()
