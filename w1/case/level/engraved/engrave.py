"""Subtract a thin, contoured outer skin from the printable W1 Level lid."""

import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely as sh
import trimesh as tm

from artwork import HERE, NAMES, Z0, design, export

DEPTH = 0.42


def solid(mesh):
    return md.Manifold(
        md.Mesh64(np.array(mesh.vertices, dtype="d"), np.array(mesh.faces, dtype="uint64"))
    )


def lid():
    source = tm.load_scene(HERE.parent / "W1-Level.3mf").geometry["Lid"]
    oriented = tm.load_mesh(HERE.parent / "Lid.3mf")
    orient = np.diag([1.0, -1.0, -1.0, 1.0])
    orient[:3, 3] = source.bounds.mean(0) - orient[:3, :3] @ oriented.bounds.mean(0)
    oriented.apply_transform(orient)
    assert np.allclose(source.bounds, oriented.bounds, atol=0.015)
    return solid(oriented), np.linalg.inv(orient)


def carve(stock, art):
    # The observer is looking toward -Y with +Z up. Screen right is -X.
    loops = [
        np.asarray(r.coords)[:-1]
        for p in sh.orient_polygons(art).geoms
        for r in [p.exterior, *p.interiors]
    ]
    panel = md.CrossSection(loops)
    assert abs(panel.area() - art.area) < 0.005
    stencil = (
        md.Manifold.extrude(panel, 48)
        .transform([[-1, 0, 0, 0], [0, 0, 1, 22], [0, 1, 0, Z0]])
        .as_original()
    )
    # The translated wall defines the curved floor. A swept solid would cut
    # away the interior wall as well. Limit the stencil to this rear skin.
    skin = stock.translate((0, -DEPTH, 0)).as_original()
    finished = stock - (stencil - skin)
    volume = stock.volume() - finished.volume()
    print(
        "cut",
        round(volume, 4),
        "expected",
        round(DEPTH * art.area, 4),
        finished.status(),
        flush=True,
    )
    assert abs(volume - DEPTH * art.area) < 0.02
    raw = finished.to_mesh64()
    tags = np.repeat(raw.run_original_id, np.diff(np.asarray(raw.run_index, dtype="int64")) // 3)
    region = np.select(
        [tags == stencil.original_id(), tags == skin.original_id()], [1, 2], default=0
    )
    mesh = tm.Trimesh(np.asarray(raw.vert_properties)[:, :3], raw.tri_verts, process=False)
    print(
        "triangles",
        np.bincount(region),
        "min area",
        mesh.area_faces.min(),
        "volume",
        mesh.is_volume,
    )
    assert (
        mesh.is_volume
        and mesh.body_count == 1
        and mesh.area_faces.min() > 0
        and min(np.bincount(region, minlength=3)) > 0
    )
    return mesh, region


def make(name, phone, cache):
    stock, orient = lid()
    for key in NAMES:
        art = design(key, name, phone)
        export(art, key, HERE)
        mesh, region = carve(stock, art)
        np.savez(cache / (key + ".npz"), points=mesh.vertices, faces=mesh.faces, region=region)
        mesh.apply_transform(orient)
        out = HERE / f"W1-Lid-{key}.3mf"
        scene = tm.Scene()
        scene.add_geometry(mesh, geom_name=key, node_name=key)
        scene.export(out)
        check = tm.load_mesh(out)
        print("export", check.is_volume, check.body_count, check.area_faces.min(), check.bounds)
        assert check.is_volume and check.body_count == 1 and check.area_faces.min() > 0
        assert abs(check.bounds[0, 2]) < 0.001 and abs(check.volume - mesh.volume) < 0.1


if __name__ == "__main__":
    info = Path(sys.argv[1])
    owner, number = info.read_text().splitlines()
    make(owner, number, info.parent)
