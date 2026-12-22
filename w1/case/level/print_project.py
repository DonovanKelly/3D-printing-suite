"""Place the two Level shells on the previous W1 plates using the P1S Standard process."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import trimesh as tm
from level import HERE, NAME, nested
from lxml import etree as et

sys.path.insert(0, str(nested.HERE / "chrono"))
import stock


def xml(node):
    et.indent(node, space="  ")
    return et.tostring(node, encoding="UTF-8", xml_declaration=True)


def replace_shell(files, root, settings, i, mesh, title, *, engraved=False, blocked=None):
    """Replace one shell, keeping its plate placement and support exclusions."""
    assert mesh.is_volume and mesh.body_count == 1 and abs(mesh.bounds[0, 2]) < 0.001
    center = mesh.bounds.mean(axis=0)
    xyz = mesh.vertices - center
    pts = "".join(f'     <vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>\n' for x, y, z in xyz)
    use = [False] * len(mesh.faces)
    if i == 2:
        # The self-supporting driver holes keep their support blockers.
        x, y, z = xyz[mesh.faces].transpose(2, 0, 1)
        z = z + center[2]
        use = ((abs(x) > 54.2) & (z < 10.31) & (z > 7.95) & (y < -2) & (y > -14)).all(axis=1)
        assert use.any()
        if engraved:
            # Each shallow cut projects by one extrusion width at most.
            # Keep automatic supports off this visible face above the hinges.
            panel = ((abs(x) < 57) & (y < -28) & (z > 16) & (z < 58)).all(axis=1)
            assert panel.any()
            use |= panel
    if blocked is not None:
        assert len(blocked) == len(mesh.faces)
        use = blocked | use
    blocker = ' paint_supports="8"'
    faces = "".join(
        f'     <triangle v1="{a}" v2="{b}" v3="{c}"{blocker if mark else ""}/>\n'
        for (a, b, c), mark in zip(mesh.faces, use, strict=True)
    )
    body = f"<mesh>\n    <vertices>\n{pts}    </vertices>\n    <triangles>\n{faces}    </triangles>\n   </mesh>".encode()
    entry = f"3D/Objects/object_{i}.model"
    part = files[entry]
    files[entry] = part.split(b"<mesh>")[0] + body + part.split(b"</mesh>")[1]
    item = root.find(f'{{*}}build/{{*}}item[@objectid="{2 * i}"]')
    transform = item.get("transform").split()
    transform[11] = str(center[2])
    item.set("transform", " ".join(transform))
    obj = settings.find(f'object[@id="{2 * i}"]')
    for prop in obj.findall('.//metadata[@key="name"]'):
        prop.set("value", title)
    for key, value in zip("xyz", center, strict=True):
        obj.find(f'.//metadata[@key="source_offset_{key}"]').set("value", str(value))
    for field in ("metadata[@face_count]", "part/mesh_stat"):
        obj.find(field).set("face_count", str(len(mesh.faces)))
    settings.findall("plate")[i - 1].find("metadata[@key='plater_name']").set("value", title)


def project(dest, thumbnails):
    # Keep plate spacing, material, supports and small parts from the validated W1 project.
    with TemporaryDirectory() as work:
        template = Path(work) / "standard.3mf"
        stock.make(template)
        with ZipFile(template) as z:
            files = {key: z.read(key) for key in z.namelist()}
    # Rebuilding in place preserves this revision's rendered thumbnails.
    if dest.exists():
        with ZipFile(dest) as z:
            for key in files:
                if (
                    key.startswith("Metadata/plate_")
                    and key.endswith(".png")
                    and key in z.namelist()
                ):
                    files[key] = z.read(key)
    model, config = "3D/3dmodel.model", "Metadata/model_settings.config"
    root, settings = et.fromstring(files[model]), et.fromstring(files[config])
    root.find('{*}metadata[@name="Title"]').text = "W1 Level"
    root.find('{*}metadata[@name="Description"]').text = (
        "Equal-depth shells with two hinges and an interlocking rim. Print plates 1 and 2 "
        "as a pair. Reuse the folding handle, captive slide and spring clamp."
    )
    for i, tag in enumerate(("Cradle", "Lid"), 1):
        mesh = tm.load_mesh(HERE / (tag + ".3mf"))
        replace_shell(files, root, settings, i, mesh, "Level " + tag.lower())
        for suffix, size in [("", 512), ("_small", 128)]:
            image = thumbnails / f"{i}_{size}.png"
            if image.exists():
                files[f"Metadata/plate_{i}{suffix}.png"] = image.read_bytes()
    files[model], files[config] = xml(root), xml(settings)
    with ZipFile(dest, "w", ZIP_DEFLATED) as z:
        for fn, blob in files.items():
            z.writestr(fn, blob)


if __name__ == "__main__":
    target = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / (NAME.replace("W1-", "W1-P1S-") + ".3mf")
    )
    project(target, target.parent)
