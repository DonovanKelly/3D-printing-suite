"""Retain W1 Level's settings, part positions, hardware plates and support blockers."""

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import trimesh as tm
from lxml import etree as et

from garden import ROOT

LEVEL = ROOT.parents[1]
sys.path.insert(0, str(LEVEL))
from print_project import replace_shell, xml

PROJECT = ROOT / "W1-P1S-Garden.3mf"


def project(
    cache,
    *,
    source=LEVEL / "W1-P1S-Level.3mf",
    output=PROJECT,
    prefix="W1-Garden",
    title="W1 Level · Wildflower Garden",
    parts="W1 Level",
):
    with ZipFile(source) as template:
        files = {key: template.read(key) for key in template.namelist()}
    model, config = "3D/3dmodel.model", "Metadata/model_settings.config"
    root, settings = et.fromstring(files[model]), et.fromstring(files[config])
    root.find('{*}metadata[@name="Title"]').text = title
    root.find('{*}metadata[@name="Description"]').text = (
        "Both Level shells have recessed floral patterns. Print plates 1 and 2 for the full wrap. "
        f"Hardware and small parts match {parts}."
    )
    for i, name in enumerate(["Cradle", "Lid"], 1):
        geom = np.load(cache / (name + ".npz"))
        mesh = tm.Trimesh(geom["points"], geom["faces"], process=False)
        mesh.apply_transform(geom["bed"])
        # Mask the shallow recesses and their borders, preserving the
        # existing supports under the latch, finger scoop and handle.
        engraved = geom["region"] != 0
        marked = np.zeros(len(mesh.vertices), bool)
        marked[mesh.faces[engraved]] = True
        blocked = marked[mesh.faces].any(axis=1)
        print(name, "triangles", len(mesh.faces), "support exclusions", sum(blocked), flush=True)
        replace_shell(files, root, settings, i, mesh, "Garden " + name.lower(), blocked=blocked)
        settings.find(f'object[@id="{i * 2}"]//metadata[@key="source_file"]').set(
            "value", f"{prefix}-{name}.3mf"
        )
        for suffix, width in [("", 512), ("_small", 128)]:
            png = cache / f"{name}_{width}.png"
            if png.exists():
                files[f"Metadata/plate_{i}{suffix}.png"] = png.read_bytes()
    files[model], files[config] = xml(root), xml(settings)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for path, content in files.items():
            archive.writestr(path, content)
    print("Built", output, flush=True)


if __name__ == "__main__":
    project(Path(sys.argv[1]))
