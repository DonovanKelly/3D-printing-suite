"""Cut the fit samples from the new shells and reuse the Level P1S profile."""

import io
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import trimesh as tm
from lxml import etree as et
from trimesh.transformations import rotation_matrix as rotate

from swing import ARMS, HERE, NAME, PRIMARY, SEAM, WALL

# Importing swing puts the Level sources on the module path.
# isort: split
from print_project import replace_shell, xml

FIT = "W1-P1S-Latch-Test.3mf"
CASE = "W1-P1S-Swing.3mf"


def sample(part, lid):
    height = 25 if lid else 44
    section = part.copy().apply_translation([0, WALL, -SEAM])
    if lid:
        section.apply_transform(rotate(np.pi, [1, 0, 0]))
    section.apply_translation([0, 0, height])
    crop = tm.creation.box([52, 32, height]).apply_translation([0, 0, height / 2 + 0.5])
    piece = section.intersection(crop, engine="manifold")
    # The feet extend inward. They leave the button and the tab clear.
    foot = tm.creation.box([52, 13, 1.6]).apply_translation([0, -5 if lid else 8, 0.8])
    return piece.union(foot, engine="manifold")


def layouts():
    case = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    test = tm.Scene()
    for name, part, x, y in [
        ("Cradle sample", sample(case["Cradle"], False), 96, 161),
        ("Lid sample", sample(case["Lid"], True), 160, 161),
        *(
            (key, tm.load_mesh(HERE / (key + ".3mf")), 128 + 37 * i, 108)
            for i, key in enumerate(ARMS, -1)
        ),
    ]:
        assert (
            part.is_volume and part.body_count == 1 and abs(part.bounds[0, 2]) < 0.001
        )
        part.apply_translation([x, y, 0] - part.bounds.mean(axis=0) * [1, 1, 0])
        test.add_geometry(part, geom_name=name, node_name=name)
    test.export(HERE / "Latch-Test.3mf")
    return {
        FIT: [test.geometry],
        CASE: [
            {key: tm.load_mesh(HERE / (key + ".3mf"))} if key else {}
            for key in ("Cradle", "Lid", None, PRIMARY)
        ],
    }


def simple_object(files, model, settings, i, name, mesh, xy, source, source_index):
    """Replace a template mesh without support painting."""
    center = mesh.bounds.mean(axis=0)
    data = tm.Scene(mesh.copy().apply_translation(-center)).export(file_type="3mf")
    with ZipFile(io.BytesIO(data)) as z:
        shape = z.read("3D/3dmodel.model").split(b"<mesh>")[1].split(b"</mesh>")[0]
    key = f"3D/Objects/object_{i}.model"
    orig = files[key]
    files[key] = (
        orig.split(b"<mesh>")[0]
        + b"<mesh>"
        + shape
        + b"</mesh>"
        + orig.split(b"</mesh>")[1]
    )
    item = model.find(f'{{*}}build/{{*}}item[@objectid="{2 * i}"]')
    item.set("transform", "1 0 0 0 1 0 0 0 1 " + " ".join(map(str, [*xy, center[2]])))
    obj = settings.find(f'object[@id="{2 * i}"]')
    for prop in obj.findall('.//metadata[@key="name"]'):
        prop.set("value", name)
    for k, v in [
        ("source_file", source),
        ("source_object_id", source_index),
        *zip(["source_offset_x", "source_offset_y", "source_offset_z"], center),
    ]:
        obj.find(f'.//metadata[@key="{k}"]').set("value", str(v))
    for field in ("metadata[@face_count]", "part/mesh_stat"):
        obj.find(field).set("face_count", str(len(mesh.faces)))
    if name in ARMS:
        for k, v in (("enable_support", "0"), ("wall_loops", "4")):
            if obj.find(f'metadata[@key="{k}"]') is None:
                obj.insert(2, et.Element("metadata", key=k, value=v))


def project(filename, layout, work):
    with ZipFile(HERE.parent / "W1-P1S-Level.3mf") as z:
        files = {n: z.read(n) for n in z.namelist()}
    doc, cfg = "3D/3dmodel.model", "Metadata/model_settings.config"
    model, settings = et.fromstring(files[doc]), et.fromstring(files[cfg])
    plates = settings.findall("plate")
    if filename == FIT:
        title = "W1 latch test"
        info = "Align the two samples at the seam. Try one pull at a time with two M3 x 16 mm screws and nuts."
        for i, (name, part) in enumerate(layout[0].items(), 1):
            simple_object(
                files,
                model,
                settings,
                i,
                name,
                part,
                part.bounds.mean(axis=0)[:2],
                "Latch-Test.3mf",
                i - 1,
            )
        for plate in plates[1:]:
            plates[0].extend(plate.findall("model_instance"))
            settings.remove(plate)
        plates[0].find('metadata[@key="plater_name"]').set("value", title)
        sequence = "Metadata/filament_sequence.json"
        files[sequence] = json.dumps(
            {"plate_1": json.loads(files[sequence])["plate_1"]}
        ).encode()
        for key in list(files):
            if key.endswith(".png") and not key.startswith("Metadata/plate_1"):
                del files[key]
    else:
        title = "W1 Level with paddle latch"
        info = "Print the new shells as a pair. Reuse the handle and any pull from the latch test."
        for i, key in enumerate(("Cradle", "Lid"), 1):
            replace_shell(
                files, model, settings, i, layout[i - 1][key], "Swing " + key.lower()
            )
        simple_object(
            files,
            model,
            settings,
            4,
            PRIMARY,
            layout[3][PRIMARY],
            [435.2, -179.2],
            "Paddle.3mf",
            0,
        )
        plates[3].find('metadata[@key="plater_name"]').set("value", "Paddle latch")
        # The old slide and clamp occupied two object slots. Keep only one.
        for node in (model.find("{*}build"), model.find("{*}resources"), plates[3]):
            node.remove(node[-1])
        settings.remove(settings.findall("object")[-1])
        for key in ("Metadata/cut_information.xml", "3D/_rels/3dmodel.model.rels"):
            root = et.fromstring(files[key])
            root.remove(root[-1])
            files[key] = xml(root)
        del files["3D/Objects/object_5.model"]
    model.find('{*}metadata[@name="Title"]').text = title
    model.find('{*}metadata[@name="Description"]').text = info
    files[doc], files[cfg] = xml(model), xml(settings)
    for i, parts in enumerate(layout, 1):
        if not parts:
            continue
        # The thumbnail renderer uses these same print meshes.
        tag = Path(filename).stem + "-" + str(i)
        tm.Scene(parts).export(work / (tag + ".stl"))
        for size, suffix in ((512, ""), (128, "_small")):
            png = work / f"{tag}-{size}.png"
            key = f"Metadata/plate_{i}{suffix}.png"
            if png.exists():
                files[key] = png.read_bytes()
            elif (HERE / filename).exists():
                with ZipFile(HERE / filename) as old:
                    files[key] = old.read(key)
            else:
                files.pop(key, None)
    with ZipFile(HERE / filename, "w", ZIP_DEFLATED) as z:
        for key, value in files.items():
            z.writestr(key, value)
    print(filename, flush=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for filename, layout in layouts().items():
        project(filename, layout, folder)
