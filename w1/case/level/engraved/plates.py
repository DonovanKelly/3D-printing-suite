"""Swap only the lid on the standard W1 Level project. File metadata is generic."""

import sys
from zipfile import ZIP_DEFLATED, ZipFile

import trimesh as tm
from lxml import etree as et

from artwork import HERE, NAMES

sys.path.insert(0, str(HERE.parent))
from print_project import replace_shell, xml


def build(key):
    with ZipFile(HERE.parent / "W1-P1S-Level.3mf") as src:
        files = {k: src.read(k) for k in src.namelist()}
    model, config = "3D/3dmodel.model", "Metadata/model_settings.config"
    root, settings = et.fromstring(files[model]), et.fromstring(files[config])
    root.find('{*}metadata[@name="Title"]').text = "W1 Level / " + key
    root.find(
        '{*}metadata[@name="Description"]'
    ).text = "Engraved W1 Level. Plate 2 replaces the plain W1 Level lid. Print this plate only if you already have the Level cradle."
    mesh = tm.load_mesh(HERE / f"W1-Lid-{key}.3mf")
    replace_shell(files, root, settings, 2, mesh, key + " lid", engraved=True)
    settings.find('object[@id="4"]//metadata[@key="source_file"]').set("value", f"W1-Lid-{key}.3mf")
    files[model], files[config] = xml(root), xml(settings)
    out = HERE / f"W1-P1S-{key}.3mf"
    if out.exists():
        # Keep the rendered plate previews across rebuilds of the same design.
        with ZipFile(out) as prior:
            for entry in ("Metadata/plate_2.png", "Metadata/plate_2_small.png"):
                files[entry] = prior.read(entry)
    with ZipFile(out, "w", ZIP_DEFLATED) as dest:
        for k, v in files.items():
            dest.writestr(k, v)
    print(key, "Plate 2", mesh.volume, flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:] or NAMES:
        build(key)
