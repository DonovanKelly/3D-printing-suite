"""Check stand geometry, installation access, inventory and exported P1S projects."""

import json
import xml.etree.ElementTree as et
from collections import Counter
from itertools import combinations, product
from zipfile import ZipFile

import numpy as np
import trimesh
from manifold3d import Manifold
from shapely import union_all

from model import (
    DEFAULT,
    INCH,
    STOPS,
    VERSIONS,
    Stand,
    box,
    cradle,
    design,
    geometry,
    shoe,
)
from plates import HERE, layouts, oriented, with_samples
from storage import bounds, fold_pose, storage_pose


def clear(a, b, label):
    m, n = a.bounding_box(), b.bounding_box()
    if any(x <= y + 1e-6 or v <= u + 1e-6 for u, x, y, v in zip(m, m[3:], n, n[3:])):
        return
    volume = (a ^ b).volume()
    assert volume < 1e-4, (label, volume)


def position(p, stop):
    return p.solid.translate((0, 0 if p.group == "base" else stop * INCH, 0))


def geometry_check(s, version):
    glb = trimesh.load_scene(HERE / (version + ".glb"))
    assert len(glb.geometry) == len(s.parts)
    fixed, moving = {}, {}
    for name, p in s.parts.items():
        mesh = geometry(p)
        exported = glb.geometry[name]
        assert exported.is_volume and exported.body_count == 1, name
        bounds = np.array(position(p, DEFAULT).bounding_box()).reshape(2, 3)
        assert np.allclose(bounds, exported.bounds * 1000, atol=0.001), name
        assert np.isclose(mesh.volume, exported.volume * 1e9, rtol=1e-4), name
        (fixed if p.group == "base" else moving)[name] = p.solid
    for group in [fixed, moving]:
        for (label, a), (other, b) in combinations(group.items(), 2):
            clear(a, b, (label, other))
    for name, p in fixed.items():
        assert p.bounding_box()[1] >= -1e-5, name
    # Include the complete example field at the table, as well as the
    # lines of sight to the spread at all ten height settings.
    x, z, high = 9.5 * INCH, 6 * INCH, 3 * INCH
    book = box((2 * x, high, 2 * z), (0, high / 2, 0))
    corners = list(product((-x, x), (0, high), (-z, z)))
    for stop in STOPS:
        h = stop * INCH
        area = Manifold.hull_points([*corners, (0, h, 0)])
        if stop == DEFAULT:
            field = Manifold.hull_points(
                [*product((-h * 2 / 3, h * 2 / 3), (0,), (-h / 2, h / 2)), (0, h, 0)]
            )
        for name, p in s.parts.items():
            solid = position(p, stop)
            clear(solid, book, (stop, name, "book"))
            clear(solid, area, (stop, name, "sight"))
            if stop == DEFAULT:
                clear(solid, field, (stop, name, "field"))
            if p.group != "base":
                for other, q in fixed.items():
                    clear(solid, q, (stop, name, other))
    print("GLB, table, book and sight lines passed at all 10 heights.")


def assembly_check(s, version):
    counts = Counter((j.diameter, j.length) for j in s.joints)
    total, big, medium = {
        "Shelf": (22, 10, 8),
        "Pack": (19, 6, 0),
        "Fold": (21, 12, 12),
    }[version]
    assert counts == Counter({(4, 16): 16, (4, 20): medium, (5, 20): big}), counts
    assert len(s.printed()) == total
    for j in s.joints:
        d = j.diameter
        # Include an allowance for a wider countersunk head in the grip check.
        assert j.length - j.grip >= {4: 3.2, 5: 4}[d] + 0.5
        for stop in STOPS if j.second == "post" else [DEFAULT]:
            for kind, sense in [(" screw", -1), (" nut", 1)]:
                hardware = position(s.parts[j.name + kind], stop)
                direction = {"y": (0, 1, 0), "-y": (0, -1, 0), "-x": (-1, 0, 0)}[
                    j.direction
                ]
                if kind == " nut" and j.second == "Boom":
                    direction = (1, 0, 0)
                travel = np.multiply(direction, 35 * sense)
                if kind == " screw":
                    # Sweep head and shaft separately to preserve the head taper.
                    delta = (
                        0,
                        0 if s.parts[j.first].group == "base" else stop * INCH,
                        0,
                    )
                    shank = j.place(
                        Manifold.cylinder(j.length, d / 2, quality=32).translate(
                            (0, 0, 0.65)
                        )
                    ).translate(delta)
                    cone = Manifold.cylinder(d / 2, d, d / 2, quality=32).translate(
                        (0, 0, 0.75)
                    )
                    rim = Manifold.cylinder(0.1, d, quality=32).translate((0, 0, 0.65))
                    head = j.place(cone + rim).translate(delta)
                    path = Manifold.batch_hull(
                        [shank, shank.translate(travel)]
                    ) + Manifold.batch_hull([head, head.translate(travel)])
                else:
                    path = Manifold.batch_hull([hardware, hardware.translate(travel)])
                for name, p in s.printed().items():
                    # Assemble the post before attaching the boom, and the
                    # moving stops before installing the screen keeper.
                    if s.parts[j.first].group == "base" and p.group != "base":
                        continue
                    if j.first == "Shoe" and p.group == "lift" and name != "Shoe":
                        # The arm slides onto the shoe after the two screws are tight.
                        continue
                    if j.first in ("End", "Side") and name == "Keeper":
                        continue
                    clear(path, position(p, stop), (j.name, kind, name, stop))
    print(version, counts, "insertion paths clear.")


def phone_check():
    for length, width in product((115, 150, 185), (55, 75, 95)):
        s = Stand()
        s.part("Boom", box((20, 36, 70), (80, -20, -83)), up="x", group="lift")
        cradle(s, length, width)
        parts = {k: p.solid for k, p in s.parts.items() if k != "Boom"}
        # The camera projection must fit within the window independently
        # of case fit. Leave 1 mm at the sides of the window.
        parts["body"] = box(
            (length, 18, width), (-21 + length / 2, 14, -22 + width / 2)
        )
        depth = min(90, width - 5)
        parts["bump"] = box((55, 8, depth), (11.5, 1, -18 + depth / 2))
        for (name, a), (other, b) in combinations(parts.items(), 2):
            clear(a, b, (length, width, name, other))
    print("Nine phone envelopes passed, including 115 × 55 and 185 × 95 mm.")


def drop_check(s, version):
    # Sweep the parts of each sliding joint along the entire insertion path.
    for side in ("Left", "Right"):
        heel = s.parts[side + " heel"].solid
        wing = s.parts[side + " wing"].solid
        # This part of the wing is a vertical prism with a constant socket.
        # Manifold projects along Z, so first make Y the extrusion axis.
        section = wing.rotate((90, 0, 0)).project()
        extended = section.extrude(100).rotate((-90, 0, 0))
        clear(extended, heel, side + " foot insertion")
    near = s.parts["Hub"].solid
    post = s.parts["Lower"].solid ^ box((32, 100, 84), (60, 50, -260))
    clear(
        Manifold.batch_hull([post, post.translate((0, 90, 0))]), near, "post insertion"
    )
    if version == "Pack":
        middle = s.parts["Middle"].solid
        clear(
            Manifold.batch_hull([middle, middle.translate((0, 65, 0))]),
            s.parts["Lower"].solid,
            "upper post insertion",
        )
        section = near.rotate((90, 0, 0)).project()
        extended = section.extrude(100).rotate((-90, 0, 0))
        for side in ("Left", "Right"):
            clear(extended, s.parts[side + " wing"].solid, side + " wing insertion")
    key = shoe()
    path = Manifold.batch_hull([key, key.translate((0, -90, 0))])
    clear(path, s.parts["Boom"].solid, "arm insertion")
    for stop in STOPS:
        for name, p in s.parts.items():
            if p.group != "lift" or name == "Shoe" or name.startswith("Height "):
                continue
            moving = position(p, stop)
            bounds = np.array(moving.bounding_box()).reshape(2, 3)
            bounds[1, 1] += 90
            volume = box(bounds[1] - bounds[0], bounds.mean(axis=0))
            for other, q in s.parts.items():
                if q.group == "base":
                    clear(volume, q.solid, (stop, name, other, "lift"))


def keeper_check(s):
    # Check the complete quarter turn and the actual screw heads near the latch.
    bar = s.parts["Keeper"].solid.translate((-66, 0, 34))
    for angle in range(91):
        rotated = bar.rotate((0, angle, 0)).translate((66, 0, -34))
        for name, p in s.parts.items():
            if name != "Keeper" and p.group != "base":
                clear(rotated, p.solid, ("swing", angle, name))
    clear(rotated, box((185, 80, 95), (71.5, 45, 25.5)), "phone loading")
    print("The keeper opens 90 degrees.")


def check_plates(s, version):
    project_layouts = layouts(version)
    parts = with_samples(s.printed())
    assert Counter(
        n for layout in project_layouts.values() for n, *_ in layout
    ) == Counter(parts.keys())
    for label, layout in project_layouts.items():
        file = HERE / "Print" / version / f"P1S-{label}.3mf"
        with ZipFile(file) as z:
            assert z.testzip() is None
            assert not any(name.endswith(".gcode") for name in z.namelist())
            settings = json.loads(z.read("Metadata/project_settings.config"))
            assert settings["printer_model"] == "Bambu Lab P1S"
            assert settings["nozzle_diameter"] == ["0.4"]
            assert settings["filament_type"] == ["PLA"]
            assert settings["enable_support"] == "0"
            assert settings["curr_bed_type"] == "Textured PEI Plate"
            assert (
                settings["sparse_infill_density"] == "10%"
                and settings["wall_loops"] == "3"
            )
            assert np.isclose(
                float(settings["layer_height"]), 0.16 if label == "02-Arm" else 0.2
            )
            for suffix in ("", "_small"):
                assert z.read(f"Metadata/plate_1{suffix}.png").startswith(b"\x89PNG")
            objects = et.fromstring(z.read("Metadata/model_settings.config")).findall(
                "object"
            )
            names = [o.find("metadata[@key='name']").get("value") for o in objects]
            assert sorted(names) == sorted(name for name, *_ in layout)
            for o in objects:
                assert all(
                    int(v) == 0
                    for k, v in o.find("part/mesh_stat").attrib.items()
                    if k != "face_count"
                )
        scene = trimesh.load_scene(file)
        meshes = scene.dump()
        assert len(meshes) == len(layout)
        placed = []
        for name, *placement in layout:
            expected = oriented(parts[name], *placement)
            (actual,) = [
                m for m in meshes if np.allclose(m.bounds, expected.bounds, atol=0.002)
            ]
            assert actual.is_volume and actual.body_count == 1, name
            assert np.isclose(actual.volume, expected.volume, rtol=1e-4), name
            (x, y, z0), (u, v, z1) = actual.bounds
            assert (
                x >= 5
                and y >= 5
                and u <= 251
                and v <= 251
                and abs(z0) < 0.001
                and z1 <= 250
            )
            assert x >= 20 or y >= 30 - 1e-4, name
            placed.append((name, union_all(actual.projected([0, 0, 1]).polygons_full)))
        for (n, pa), (m, pb) in combinations(placed, 2):
            # A small part can nest inside an empty corner of the tray.
            assert pa.distance(pb) >= 3.99, (n, m, pa.distance(pb))
        print(label, len(layout), "independent solids verified on the P1S bed.")


def check_storage(s, version):
    groups, poses = storage_pose(s, version)
    stored = json.loads((HERE / "poses.json").read_text())[version]
    for k, m in groups.items():
        assert m == stored["groups"][s.parts[k].group + "_" + k.replace(" ", "_")]
        assert np.allclose(poses[m], stored["matrices"][m], atol=1e-6)
    boxes = bounds(s, groups, poses)
    span = np.max([v[1] for v in boxes.values()], axis=0) - np.min(
        [v[0] for v in boxes.values()], axis=0
    )
    assert np.allclose(
        span,
        {
            "Shelf": [660, 136.65, 382],
            "Pack": [430, 170, 308],
            "Fold": [661.65, 785.8, 121],
        }[version],
    )
    print(version, "storage in mm", span)
    if version != "Fold":
        for (a, b), (c, d) in combinations(boxes.values(), 2):
            assert np.any((a > d) | (c > b))
        return
    # The feet and the arm have separate pivots. The screw heads stay on the frame.
    fixed = {
        k: position(s.parts[k], DEFAULT)
        for k, m in groups.items()
        if m in ("rail", "post")
    }
    for angle in range(91):
        matrices = fold_pose(angle)
        for k, m in groups.items():
            if k in fixed:
                continue
            moving = position(s.parts[k], DEFAULT).transform(matrices[m][:3, :])
            assert moving.bounding_box()[1] > -1e-6, (angle, k)
            for n, q in fixed.items():
                clear(moving, q, (angle, k, n))
    # The three moving sections never overlap along their common pivot axis.
    for a, b in combinations(["Left", "Right", "arm"], 2):
        assert boxes[a][1][0] < boxes[b][0][0] or boxes[b][1][0] < boxes[a][0][0]


if __name__ == "__main__":
    phone_check()
    for version in VERSIONS:
        print(version)
        stand = design(version)
        geometry_check(stand, version)
        assembly_check(stand, version)
        if version != "Fold":
            drop_check(stand, version)
        keeper_check(stand)
        check_storage(stand, version)
        check_plates(stand, version)
