"""Make a separate comparison slice with stock P1S walls, infill and skins."""

import json
import sys
import xml.etree.ElementTree as et
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def make(dest):
    source = Path(__file__).resolve().parents[1] / "W1-P1S-Nested.3mf"
    with ZipFile(source) as z:
        files = {k: z.read(k) for k in z.namelist()}
    cfg = "Metadata/project_settings.config"
    d = json.loads(files[cfg])
    # Keep required supports and orientation from the case project.
    d.update(
        wall_loops="2",
        bottom_shell_layers="3",
        sparse_infill_density="15%",
        sparse_infill_pattern="grid",
        detect_floating_vertical_shell="1",
        seam_position="aligned",
    )
    files[cfg] = json.dumps(d, indent=2).encode()
    cfg = "Metadata/model_settings.config"
    settings = et.fromstring(files[cfg])
    for obj in settings.findall("object"):
        for prop in list(obj.findall("metadata")):
            if prop.get("key") in ("wall_loops", "sparse_infill_density"):
                obj.remove(prop)
    files[cfg] = et.tostring(settings, encoding="utf-8", xml_declaration=True)
    assert dest.resolve() != source
    with ZipFile(dest, "w", ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(k, v)


if __name__ == "__main__":
    make(Path(sys.argv[1]))
