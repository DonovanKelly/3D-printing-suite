"""Check the supplied, nominal W1 case against the adjacent pump mesh.

Run after design.py. Uses trimesh, numpy, lxml, networkx and python-fcl.
This samples rigid geometry. Printed tolerances and retention require a test print.
"""

from argparse import ArgumentParser
from pathlib import Path

import numpy as np
import trimesh as tm
from trimesh.collision import CollisionManager
from trimesh.transformations import rotation_matrix, translation_matrix

from hardware import GRIP, PIVOT, fasteners

HERE = Path(__file__).resolve().parent


def turn(deg):
    return rotation_matrix(np.radians(-deg), [1, 0, 0], PIVOT)


def hardware_fit(model):
    case = CollisionManager()
    fixture = CollisionManager()
    for name, mesh in model.items():
        case.add_object(name, mesh)
        if name in ("Slide", "Clamp"):
            fixture.add_object(name, mesh)
    for head in (6.0, 6.72):
        pieces = list(fasteners(head))
        # Check the two screw head sizes and the paths of all six nuts.
        # Move the nuts slightly off the flat bearing face for collision tests.
        hardware = CollisionManager()
        for i, (name, mesh) in enumerate(pieces):
            assert mesh.is_volume
            side = np.sign(mesh.centroid[0])
            if name.endswith("nut"):
                contact = {
                    "Slide nut": [0, 0.02, 0],
                    "Hinge nut": [-side * 0.02, 0, 0],
                    "Pivot nut": [-side * 0.02, 0, 0],
                }[name]
                for dy in np.arange(0, 25.1 if name == "Pivot nut" else 12.1, 0.5):
                    pose = translation_matrix(
                        np.array(contact) + ([0, 0, -dy] if name == "Pivot nut" else [0, dy, 0])
                    )
                    # Load the two clamp nuts before offering the clamp to the rail.
                    target = fixture if name == "Slide nut" and dy > 0 else case
                    assert not target.in_collision_single(mesh, transform=pose), (name, dy)
            else:
                assert not case.in_collision_single(mesh), (name, head)
            assert not hardware.in_collision_single(mesh), name
            hardware.add_object(str(i), mesh)
        pins = [mesh for name, mesh in pieces if name == "Pin"]
        gap = pins[1].bounds[0, 0] - pins[0].bounds[1, 0]
        assert gap > 1.8
        print(f"M3 head {head} mm, space between screw tips {gap:.2f} mm")
    return list(fasteners())


def check(reference):
    model = tm.load_scene(HERE / "W1-Case.3mf").geometry
    assert set(model) == {"Cradle", "Lid", "Handle", "Slide", "Clamp"}
    for name, m in model.items():
        part = tm.load(HERE / "parts" / f"{name}.3mf", force="mesh")
        for mesh in (part, m):
            assert mesh.is_volume and mesh.body_count == 1 and mesh.area_faces.min() > 0
        assert abs(part.bounds[0, 2]) < 1e-4
        assert np.allclose(sorted(m.extents), sorted(part.extents), atol=0.02)
        print(name, "on bed in mm", part.extents.round(2))

    parts = hardware_fit(model)
    base = tm.util.concatenate([model["Cradle"]] + [m for k, m in parts if k in ("Pin", "Hinge nut")])
    frame = tm.util.concatenate(
        [model["Lid"]] + [m for k, m in parts if k in ("Handle pin", "Pivot nut")]
    )
    stationary = CollisionManager()
    stationary.add_object("frame", frame)
    grip = CollisionManager()
    grip.add_object("grip", model["Handle"])

    def fold(deg):
        return rotation_matrix(np.radians(deg), [1, 0, 0], GRIP)

    for degrees in range(-90, 1):
        grip.set_transform("grip", fold(degrees))
        assert not stationary.in_collision_other(grip), degrees
    end_height = max(frame.bounds[1, 2], model["Handle"].copy().apply_transform(fold(0)).bounds[1, 2])
    print("Folds to front, folded height in mm", round(end_height, 2))
    assert frame.bounds[1, 2] - model["Handle"].bounds[1, 2] > 0.65
    cap = tm.util.concatenate([frame, model["Handle"]])
    original = tm.load(reference, force="mesh")
    assert original.is_volume
    print("Reference pump in mm", original.extents.round(2))
    pumps = CollisionManager()
    pair = []
    for i in (-1, 1):
        p = original.copy().apply_transform(rotation_matrix(i * np.pi / 2, [0, 0, 1]))
        p.apply_translation([i * 3.3, 0, 3])
        if pair:
            assert pumps.min_distance_single(p) > 6.5
        pair.append(p)
        pumps.add_object(str(i), p)
    assert not pumps.in_collision_single(base)
    # Exclude the designed contacts with the floor and foot shelves.
    walls = base.submesh([np.flatnonzero(base.triangles_center[:, 2] > 7)], append=True, repair=False)
    margin = pumps.min_distance_single(walls)
    assert margin >= 1.6
    print("Cradle above seats, nearest distance in mm", round(margin, 3))

    lower = CollisionManager()
    lower.add_object("base", base)
    slide = tm.util.concatenate(
        [model["Slide"], model["Clamp"]] + [m for k, m in parts if k in ("Slide screw", "Slide nut")]
    )
    # With the lid open, offer the front jaw to the left side of the track
    # and slide the keyed clamp and nuts in from below.
    upper_jaw = CollisionManager()
    lower_jaw = CollisionManager()
    upper_jaw.add_object("front", model["Slide"])
    lower_jaw.add_object(
        "clamp", tm.util.concatenate([model["Clamp"]] + [m for k, m in parts if k == "Slide nut"])
    )
    for dz in np.linspace(0, 25, 101):
        upper_jaw.set_transform("front", translation_matrix([0, -dz, 0]))
        lower_jaw.set_transform("clamp", translation_matrix([0, 0, -dz]))
        assert not lower.in_collision_other(upper_jaw), dz
        assert not lower.in_collision_other(lower_jaw), dz
    # Allow 0.02 mm on the common flat face while sliding the key home.
    upper_jaw.set_transform("front", translation_matrix([0, -0.02, 0]))
    for dz in np.linspace(0, 20, 81):
        lower_jaw.set_transform("clamp", translation_matrix([0, 0, -dz]))
        assert not upper_jaw.in_collision_other(lower_jaw), dz
    print("Both jaws clear the base during assembly")
    # Both tongues should run freely in the grooves. Push past the end
    # positions by 0.6 mm to confirm the end walls stop the carriage.
    guide = CollisionManager()
    guide.add_object("both", tm.util.concatenate([base, frame]))
    moving_slide = CollisionManager()
    moving_slide.add_object("slider", slide)
    for dx in np.linspace(0, 27.2, 137):
        moving_slide.set_transform("slider", translation_matrix([dx, 0, 0]))
        assert not guide.in_collision_other(moving_slide), dx
    for dx in (-0.6, 27.8):
        assert lower.in_collision_single(slide, transform=translation_matrix([dx, 0, 0]))
    # Even with the lower jaw resting against its rail, a locked slide
    # must catch the upper tongue when the lid starts to lift.
    locked = CollisionManager()
    locked.add_object("locked", slide, transform=translation_matrix([0, 0, 0.43]))
    assert locked.in_collision_single(frame, transform=turn(0.5))
    lower.add_object("parked", slide, transform=translation_matrix([27.2, 0, 0]))
    moving = CollisionManager()
    moving.add_object("top", frame)
    for a in np.arange(0.025, 4, 0.025):
        moving.set_transform("top", turn(a))
        assert not lower.in_collision_other(moving), a
    print("Slide travel 27.2 mm, both stops positive and lid blocked when locked")
    play = []
    for angle in range(0, 119, 2):
        moving.set_transform("top", turn(angle))
        play.append(pumps.min_distance_other(moving))
        if angle:
            assert not lower.in_collision_other(moving), angle
    assert min(play) >= 1.7
    print("Lid to pumps over 0 to 118 degrees, minimum sampled mm", round(min(play), 3))

    # Sweep the lid again at both handle stops.
    moving.remove_object("top")

    for stop in (-90, 0):
        for angle in range(0, 119, 2):
            grip.set_transform("grip", turn(angle) @ fold(stop))
            assert not lower.in_collision_other(grip)
            assert not pumps.in_collision_other(grip)
    # Check that both units can be lowered into the open case.
    lower.add_object("open lid", cap, transform=turn(108))
    for dz in range(0, 161, 2):
        for name in ("-1", "1"):
            pumps.set_transform(name, translation_matrix([0, 0, dz]))
        assert not lower.in_collision_other(pumps), dz
    print("Passed insertion, lid motion and handle swing checks")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("pump", nargs="?", type=Path, default=HERE.parent / "Zomee-W1.3mf")
    check(parser.parse_args().pump)
