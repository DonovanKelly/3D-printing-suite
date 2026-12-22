"""Cut a garden around the Level case, leaving both inner walls and joints intact."""

import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely as sh
import trimesh as tm

from garden import HALF, ROOT, R, clean, crown, lower, sole, upper

# Shared Level artwork and preview helpers live beside the original lid designs.
sys.path.insert(0, str(ROOT.parent))
from artwork import Z0, design
from engrave import DEPTH, solid

LEVEL = ROOT.parents[1]
SCALE = 0.99545
FLAT = 0.4


def stock_shell(name, source=LEVEL, assembly="W1-Level.3mf"):
    part = tm.load_mesh(source / (name + ".3mf"))
    ref = tm.load_scene(source / assembly).geometry[name]
    t = np.diag([1.0, -1.0, -1.0, 1.0]) if name == "Lid" else np.eye(4)
    t[:3, 3] = ref.bounds.mean(axis=0) - t[:3, :3] @ part.bounds.mean(axis=0)
    part.apply_transform(t)
    assert np.allclose(ref.bounds, part.bounds, atol=0.01)
    return solid(part).as_original(), np.linalg.inv(t)


def radial(s, z):
    # The section at the belt has a straight center and two rounded ends.
    # Continue the map through the back so centered flowers never split.
    s = (s + HALF) % (2 * HALF) - HALF
    u = abs(s)
    theta = np.clip((u - 18) / R, 0, np.pi)
    x = np.sign(s) * (np.minimum(u, 18) - np.maximum(u - 190, 0) + R * np.sin(theta))
    y = -R * np.cos(theta)
    # Approximate shoulder and foot radii for the two sides of a wide
    # cutting tool. The stock itself defines both surfaces of the recess.
    h = np.interp(
        z,
        [5, 8, 12, 16, 22, 30, 42, 90, 100, 110, 119, 125, 135, 142],
        [
            -15.9,
            -13.5,
            -10.3,
            -7.9,
            -4.8,
            -1.75,
            0.22,
            0.25,
            -0.95,
            -3.7,
            -8.8,
            -11.1,
            -12.4,
            -12.5,
        ],
    )
    return np.c_[x, y] / np.hypot(x, y)[:, None], np.hypot(x, y) + h


def rings(p):
    return [np.array(loop.coords)[:-1] for loop in (p.exterior, *p.interiors)]


def wrap(g):
    parts = []
    faces = []
    count = 0
    for poly in sh.orient_polygons(sh.segmentize(g, 1.25)).geoms:
        contours = rings(poly)
        triangles = np.array(md.triangulate(contours, 1e-8, False), dtype=np.int64)
        coords = np.concatenate(contours)
        n = len(coords)
        edges = np.arange(n)
        next_pt = edges + 1
        breaks = np.cumsum([len(c) for c in contours])
        next_pt[breaks - 1] = np.r_[0, breaks[:-1]]
        # Triangulate in the unwrapped domain. Corresponding points on
        # both layers lie on a common radial line through the case.
        s, z = coords.T
        unit, r = radial(s, z)
        parts.extend([np.c_[unit * (r + d)[:, None], z] for d in (-4.4, 4.4)])
        faces.append(
            np.vstack(
                [
                    triangles[:, ::-1],
                    triangles + n,
                    np.c_[edges, next_pt, next_pt + n],
                    np.c_[edges, next_pt + n, edges + n],
                ]
            )
            + count
        )
        count += 2 * n
    body = md.Manifold(md.Mesh64(np.vstack(parts), np.vstack(faces).astype("uint64"))).as_original()
    print("Wrap", body.status(), body.num_tri(), len(g.geoms), g.area, flush=True)
    assert body.status() == md.Error.NoError
    return body


def prism(g, h):
    section = md.CrossSection([c for p in sh.orient_polygons(g).geoms for c in rings(p)])
    return md.Manifold.extrude(section, h)


def carve(name, stock, art, text):
    lid = name == "Lid"
    cap = clean(crown() if lid else sole())
    stencil = wrap(art)
    floor = stock.scale((SCALE, SCALE, 1)).as_original()
    side = stock - (stencil - floor)
    print(
        name,
        "side",
        round(stock.volume() - side.volume(), 3),
        "mean",
        round((stock.volume() - side.volume()) / art.area, 3),
        side.status(),
        flush=True,
    )
    assert 0.21 < (stock.volume() - side.volume()) / art.area < 0.46
    flat = prism(cap, 2).translate((0, 0, 141.7 - FLAT if lid else 1 + FLAT - 2)).as_original()
    result = side - flat
    print("cap removed", side.volume() - result.volume(), "expected", cap.area * FLAT, flush=True)
    assert abs(side.volume() - result.volume() - cap.area * FLAT) < 0.035
    floors = [floor.original_id()]
    if lid:
        panel = (
            prism(text, 48).transform([[-1, 0, 0, 0], [0, 0, 1, 22], [0, 1, 0, Z0]]).as_original()
        )
        back = stock.translate((0, -DEPTH, 0)).as_original()
        floors.append(back.original_id())
        volume = result.volume()
        result = result - (panel - back)
        print(
            "contact removed", volume - result.volume(), "expected", text.area * DEPTH, flush=True
        )
        assert abs(volume - result.volume() - text.area * DEPTH) < 0.02
    raw = result.to_mesh64()
    ids = np.repeat(raw.run_original_id, np.diff(np.array(raw.run_index, dtype="int64")) // 3)
    mesh = tm.Trimesh(np.asarray(raw.vert_properties)[:, :3], raw.tri_verts, process=False)
    capface = (ids == flat.original_id()) & (abs(mesh.face_normals[:, 2]) > 0.99)
    region = np.select(
        [ids == stock.original_id(), np.isin(ids, floors) | capface], [0, 2], default=1
    )
    print(
        "result",
        result.status(),
        np.bincount(region),
        "solid",
        mesh.is_volume,
        "minimum",
        mesh.area_faces.min(),
        "bounds",
        mesh.bounds,
        flush=True,
    )
    assert mesh.is_volume and mesh.body_count == 1 and mesh.area_faces.min() > 0
    return mesh, region


def save(name, cache, mesh, region, bed, path):
    np.savez(
        cache / (name + ".npz"), points=mesh.vertices, faces=mesh.faces, region=region, bed=bed
    )
    mesh.apply_transform(bed)
    scene = tm.Scene()
    scene.add_geometry(mesh, geom_name=name, node_name=name)
    scene.export(path)
    check = tm.load_mesh(path)
    print(
        "reimported",
        check.is_volume,
        check.body_count,
        check.area_faces.min(),
        check.volume,
        flush=True,
    )
    assert check.is_volume and check.body_count == 1 and check.area_faces.min() > 0
    assert abs(check.volume - mesh.volume) < 0.1 and abs(check.bounds[0, 2]) < 0.001


def make(name, cache, contact):
    stock, bed = stock_shell(name)
    art = clean(upper() if name == "Lid" else lower())
    text = design("Wildflowers", *contact.read_text().splitlines()) if name == "Lid" else None
    mesh, region = carve(name, stock, art, text)
    save(name, cache, mesh, region, bed, ROOT / f"W1-Garden-{name}.3mf")


if __name__ == "__main__":
    for body in sys.argv[3:] or ["Cradle", "Lid"]:
        make(body, Path(sys.argv[1]), Path(sys.argv[2]))
