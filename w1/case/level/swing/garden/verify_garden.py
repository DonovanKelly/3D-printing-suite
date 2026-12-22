"""Check the delivered P1S shells and exercise the installed paddle."""

import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import shapely as sh
import trimesh as tm
from lxml import etree as et

from garden_paddle import PROJECT, SWING, lettering, stock_shell

# garden_paddle adds the shared engraving sources to the module path.
# isort: split
from artwork import Z0
from check import check
from engrave import DEPTH

sys.path.insert(0, str(SWING))
from verify_swing import check_case, check_pivots, check_snap, installed


def printed_shells(cache):
    with ZipFile(PROJECT) as project, ZipFile(SWING / "W1-P1S-Swing.3mf") as original:
        assert project.testzip() is None
        for key in (
            "3D/Objects/object_3.model",
            "3D/Objects/object_4.model",
            "Metadata/project_settings.config",
        ):
            assert project.read(key) == original.read(key)
        meta = et.fromstring(project.read("Metadata/model_settings.config"))
        assert len(meta.findall("plate")) == 4
        for i, name in enumerate(("Cradle", "Lid"), 1):
            data = np.load(cache / f"{name}.npz")
            obj = et.fromstring(project.read(f"3D/Objects/object_{i}.model"))
            xyz = [[float(p.get(k)) for k in "xyz"] for p in obj.iterfind(".//{*}vertex")]
            triangles = obj.findall(".//{*}triangle")
            faces = [[int(t.get(k)) for k in ("v1", "v2", "v3")] for t in triangles]
            blocked = np.array([t.get("paint_supports") == "8" for t in triangles])
            region = data["region"]
            assert blocked[region != 0].all() and not blocked.all()
            part = meta.find(f'object[@id="{2 * i}"]/part')
            center = [
                float(part.find(f'metadata[@key="source_offset_{k}"]').get("value")) for k in "xyz"
            ]
            mesh = tm.Trimesh(xyz, faces, process=False)
            assert mesh.is_volume and mesh.body_count == 1 and mesh.area_faces.min() > 0
            mesh.apply_translation(center)
            assert abs(mesh.bounds[0, 2]) < 0.001
            mesh.apply_transform(np.linalg.inv(data["bed"]))
            assert np.array_equal(mesh.faces, data["faces"])
            assert np.max(abs(mesh.vertices - data["points"])) < 1e-6
            print(name, len(mesh.faces), "faces,", blocked.sum(), "support exclusions")
            yield name, mesh, region


def verify(cache):
    g = tm.load_scene(SWING / "W1-Swing.3mf").geometry
    for name, part, region in printed_shells(cache):
        stock, _ = stock_shell(name, SWING, "W1-Swing.3mf")
        check(name, cache, stock)
        # The rear panel follows the original curve at a fixed depth along Y.
        if name == "Lid":
            art = lettering()
            x, y, z = part.triangles_center.T
            panel = (region == 2) & (y > 22) & sh.contains_xy(art, -x, z - Z0)
            projected = part.triangles[panel][:, :, [0, 2]] * [-1, 1] - [0, Z0]
            carved = sh.union_all(sh.polygons(projected))
            assert art.symmetric_difference(carved).area < 0.001
            for p in part.triangles_center[panel]:
                surface = stock.ray_cast(p, p + [0, 1, 0])[0].position
                assert abs(surface[1] - p[1] - DEPTH) < 1e-5
            print(panel.sum(), "rear panel samples at", DEPTH, "mm")
        g[name] = part
    paddle = {"Paddle": installed("Paddle")}
    check_pivots(g, paddle)
    check_snap(g, paddle)
    check_case(g, paddle)


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
