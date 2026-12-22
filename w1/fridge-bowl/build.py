"""Open W1 bowl from the case cradle. Dimensions in millimeters."""

import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh as tm
from trimesh.collision import CollisionManager
from trimesh.transformations import rotation_matrix, translation_matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "case"))
from design import Case

NAME = "W1-Fridge-Bowl"
SIZE = [159, 123, 68]


def model():
    c = Case()
    # Keep the lower shell's dimensions and omit lid and fastener parameters.
    unused = {
        "PumpHeight",
        "RoofPlay",
        "Height",
        "Axle",
        "HeadSeat",
        "NutWidth",
        "NutSlot",
        "Crown",
        "BailAxis",
    }
    c.steps = [s for s in c.steps if s["params"]["name"] not in unused]
    c.shell(lid=False)
    # Replace the lid seam chamfer with rounds on both sides of the 2.5 mm rim.
    assert c.steps[-1]["params"]["name"] == "Cradle seam"
    c.steps.pop()
    c.add(
        "solid.fillet",
        body="Cradle",
        name="Rounded rim",
        radius=1,
        edges=[[79.5, 0, 68], [77, 0, 68]],
    )
    c.locate()
    c.add("appearance.assign", bodies=["Cradle"], color="#F9F6EF")
    c.add("browser.visibility", items=c.sketches, visible=False)
    c.add("body.print_face", body="Cradle", point=[0, 0, 0])
    c.add("body.print_faces")
    return c


def check_fit(bowl, reference):
    pump = tm.load_mesh(reference)
    assert pump.is_volume
    pumps = CollisionManager()
    for side in (-1, 1):
        part = pump.copy().apply_transform(rotation_matrix(side * np.pi / 2, [0, 0, 1]))
        part.apply_translation([side * 3.3, 0, 3])
        if side == 1:
            assert pumps.min_distance_single(part) > 6.5
        pumps.add_object(str(side), part)

    # Omit the floor and support pads from the wall clearance measurement only.
    walls = bowl.submesh([bowl.triangles_center[:, 2] > 7], append=True, repair=False)
    margin = pumps.min_distance_single(walls)
    assert margin >= 1.6
    for lift in range(69):
        assert not pumps.in_collision_single(bowl, transform=translation_matrix([0, 0, -lift]))
    print(reference.relative_to(HERE.parent), f"straight insertion OK, clearance {margin:.3f} mm")


def main():
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        dest = Path(tmp) / NAME
        c = model()
        assert c.run("--results")[-1]["all_set"]
        for ext in (".3mf", ".stl"):
            c.add(
                "file.export",
                path=str(dest.with_suffix(ext)),
                lay_on_print_faces=True,
                chord=0.03,
                curved_faces="chord",
                flat_faces="compact",
            )
        report = c.run("--save", str(dest) + ".sc", "--out", str(dest) + ".step")
        (body,) = report["bodies"]
        bounds = body["bbox"]
        assert body["closed"] and np.allclose(
            np.subtract(bounds["max"], bounds["min"]), SIZE, atol=0.02
        )
        for ext in (".stl", ".3mf"):
            bowl = tm.load_mesh(dest.with_suffix(ext))
            assert bowl.is_volume and bowl.body_count == 1 and bowl.euler_number == 2
            assert bowl.area_faces.min() > 0 and np.allclose(bowl.extents, SIZE, atol=0.02)
            assert np.allclose(bowl.bounds.mean(axis=0), [0, 0, 34], atol=0.01)
            print(ext, bowl.extents.round(3), "mm")
        for folder in (HERE.parent, HERE.parent / "v4"):
            check_fit(bowl, folder / "Zomee-W1.3mf")
        for ext in (".sc", ".step", ".3mf", ".stl"):
            dest.with_suffix(ext).replace(HERE / (NAME + ext))


if __name__ == "__main__":
    main()
