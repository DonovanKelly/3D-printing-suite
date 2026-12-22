"""Rebuild the Cascade wallet and five-card drawer from the two user-provided STL files.
Usage: python build.py /path/to/Cascade+card+wallet+V2.zip [output_dir]
Python 3.12, numpy, trimesh, manifold3d, networkx and scipy. All lengths in mm.

Assembly frame: Z toward the credit-card opening, +Y toward the cash clip,
+X is the drawer opening. Y=0 is the outside face of the original flat body.
"""

import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import manifold3d as md
import numpy as np
import trimesh as tm

M = md.Manifold
C = md.CrossSection
# Drawer, pocket and printing clearances
LOW, HIGH = 2.4, 97.0
LEFT, RIGHT = -28.30, 29.80
# Keep the width, length and credit-card mechanism. Move the clip bed out by the extra pocket depth.
CARD_WIDTH, CARD_LENGTH = 50.0, 88.0
CARD_X, CARD_Z = -1.20, 50.90
PAPER_GAP = 0.50
WELL = (
    CARD_X - CARD_WIDTH / 2 - PAPER_GAP,
    CARD_X + CARD_WIDTH / 2 + PAPER_GAP,
    CARD_Z - CARD_LENGTH / 2 - PAPER_GAP,
    CARD_Z + CARD_LENGTH / 2 + PAPER_GAP,
)
# Five 0.45 mm sheets, plus 0.15 mm below the lip. 12 layers at 0.20 mm.
COUNT = 5
CARD_THICKNESS = 0.45
GAP, SKIN, RIM = 0.30, 0.80, COUNT * CARD_THICKNESS + 0.15
LIP = GAP + SKIN + RIM
DEPTH = 2 * GAP + SKIN + RIM
OUTSIDE = DEPTH + 1.10
LIFT = OUTSIDE + 1.50
TRAVEL = 34.0
GRIPS = [29.0, 72.8]


def source(archive):
    with ZipFile(archive) as z:

        def read(name):
            m = tm.load(BytesIO(z.read(name)), file_type="stl")
            obj = sorted(m.split(only_watertight=False), key=lambda a: -a.volume)
            for a in obj:
                assert a.is_volume
            origin = [125.0, obj[0].bounds[1, 1], 0.0]
            return [solid(a.apply_translation(-np.array(origin))) for a in obj]

        plain, spare = read("Card wallet V2.stl")
        _pocket, lever, clip = read("Card wallet V2 with money clip.STL")
    assert abs(spare.volume() - lever.volume()) < 0.02
    assert abs(plain.volume() - 29257.74) < 0.02
    return plain, lever, clip


def solid(m):
    return M(md.Mesh64(np.asarray(m.vertices), np.asarray(m.faces, dtype=np.uint64)))


def mesh(m):
    assert m.status() == md.Error.NoError, m.status()
    out = m.to_mesh64()
    part = tm.Trimesh(out.vert_properties[:, :3], out.tri_verts, process=False)
    assert part.is_volume
    return part


def poly(points):
    p = np.array(points, dtype=float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) < 0:
        p = p[::-1].copy()
    return C([p])


def xz(shape, lo, hi):
    if not isinstance(shape, C):
        shape = poly(shape)
    return shape.extrude(hi - lo).rotate((90, 0, 0)).translate((0, hi, 0))


def box(x1, x2, y1, y2, z1, z2):
    return M.cube([x2 - x1, y2 - y1, z2 - z1]).translate((x1, y1, z1))


def rounded(x1, x2, z1, z2, r):
    return (
        C.square((x2 - x1 - 2 * r, z2 - z1 - 2 * r))
        .translate((x1 + r, z1 + r))
        .offset(r, quality=48)
    )


def arc(x, z, r, a, b, n=12):
    return [
        (x + r * np.cos(t), z + r * np.sin(t))
        for t in np.linspace(np.radians(a), np.radians(b), n + 1)
    ]


def pad(center, outer=False):
    # 45 degree ends on the two thumb keys and their sockets. The sockets
    # extend out of the side so neither key can hang up during extraction.
    z = center
    if outer:
        return [
            (24.45, z - 6.35),
            (26.45, z - 8.35),
            (34, z - 8.35),
            (34, z + 8.35),
            (26.45, z + 8.35),
            (24.45, z + 6.35),
        ]
    return [
        (24.85, z - 6.15),
        (26.6, z - 7.9),
        (RIGHT, z - 7.9),
        (RIGHT, z + 7.9),
        (26.6, z + 7.9),
        (24.85, z + 6.15),
    ]


def cover():
    # The back is its own clip bed. Its left shoulder reproduces the
    # original welded root, with the original 1.5 mm recess at the bend.
    profile = poly(
        [
            (-30, 0),
            *arc(-28.40, LIFT - 1.60, 1.60, 180, 90),
            (-26, LIFT),
            (-24.5, OUTSIDE),
            (20.6, OUTSIDE),
            *arc(28.7, OUTSIDE - 0.40, 1.3, 96, 0),
            (30, 0),
        ]
    )
    # Keep the original front finger scallop and taper the outer cap.
    outline = poly(
        [
            (-26.75, 0),
            (26.75, 0),
            (30, 3.25),
            (30, 96.6),
            (27.1, 99.5),
            (17, 99.5),
            (8, 98.6),
            (-8, 98.6),
            (-17, 100.4),
            (-27, 100.4),
            (-30, 97.4),
            (-30, 3.25),
        ]
    )
    back = profile.extrude(103) ^ xz(outline, -1, 8)
    # Close the radius at the long edges, while leaving the bearing hole
    # and both flexible cutouts at the mouth completely clear.
    for sign in (-1, 1):
        side = xz(
            [
                (sign * x, z)
                for x, z in [
                    (21.60, 0),
                    (26.75, 0),
                    (30, 3.25),
                    (30, 93.2),
                    (28, 95.2),
                    (27, 95.2),
                    (27, 5.4),
                ]
            ],
            -2.0,
            0.01,
        )
        corner = poly(
            [
                (sign * x, y)
                for x, y in [
                    (21, -2.1),
                    (28, -2.1),
                    *arc(28, 0, 2, -90, 0),
                    (30, 0.2),
                    (21, 0.2),
                ]
            ]
        )
        back += side ^ corner.extrude(100)
    # Give the short bridge over the slot a landing on the back of the
    # thumb scallop. The bevel stays outside the credit-card channel.
    landing = poly([(-1.15, 93.0), (0, 93.0), (0, 98.6), (-1.15, 95.0)])
    back += landing.extrude(20).rotate((90, 0, 90)).translate((-10, 0, 0))
    # Opening height and inset stop at the far side.
    back -= box(LEFT - GAP, 35, 0, DEPTH, LOW - GAP, HIGH + GAP)
    # Two detent valleys, connected by a shallow guide. A square shoulder
    # at the end catches the tooth. The tooth slopes in the insertion direction.
    stop = TRAVEL - 20.0
    track = [
        (-24.0, 2.10),
        (-23.55, 1.10),
        (-19.75, 1.10),
        (-18.65, 2.1),
        (-17.65, 2.1),
        (-16.45, 1.1),
        (stop - 4.35, 1.1),
        (stop - 3.30, 1.85),
        (stop - 2.70, 1.85),
        (stop - 1.75, 1.10),
        (stop, 1.10),
        (stop, 2.10),
        (stop, 2.6),
        (-24.0, 2.6),
    ]
    back -= xz(track, 0, DEPTH)
    for z in GRIPS:
        back -= xz(pad(z, True), DEPTH - 0.2, 8)
    return back


def drawer():
    lip = LIP
    # 0.8 mm sheet carries all five cards as one stack. The well has almost
    # square corners so the tips of the paper aren't pressed into a fillet.
    outline = rounded(LEFT, RIGHT, LOW, HIGH, 1.10)
    tray = xz(outline, GAP, lip)
    tray -= xz(rounded(*WELL, 0.30), GAP + SKIN, 8)
    # The long slit creates an integral leaf spring. Full radii at the
    # closed end keep the root free of inside corners.
    slit = rounded(-25.35, -7.25, 3.75, 5.10, 0.66)
    slit += rounded(-25.35, -24.00, 1.2, 5.10, 0.66)
    tray -= xz(slit, -1, 6)
    # 1.0 mm tooth. A ramp for assembly and an upright retaining face.
    tooth = [(-23.20, LOW + 0.05), (-21.35, 1.40), (-20.0, 1.40), (-20.0, LOW + 0.05)]
    tray += xz(tooth, GAP, lip)
    # Thumb cutout passes under the long edge for a two-sided pinch.
    thumb = C.circle(13.2, 96).translate((29.6, 50.9))
    thumb += C.square((8, 26.4)).translate((29.6, 37.7))
    tray -= xz(thumb, -1, 7)
    for z in GRIPS:
        top = lip + 1.90
        key = xz(pad(z), lip - 0.1, top)
        # Keep a rounded step where the paper lifts past the key.
        key = key ^ poly(
            [
                (24.7, lip - 0.20),
                (RIGHT, lip - 0.20),
                (RIGHT, top - 0.30),
                *arc(RIGHT - 0.30, top - 0.30, 0.30, 0, 90)[1:],
                *arc(25.45, top - 0.60, 0.60, 90, 180),
            ]
        ).extrude(104)
        # Three raised flutes for traction under a thumb. Keep the ends
        # below the profile of the clip, even on the tallest rib.
        for x in (25.65, 27.22, 28.79):
            key += (
                poly(
                    [
                        (x - 0.55, top - 0.04),
                        (x - 0.27, top + 0.50),
                        (x + 0.27, top + 0.50),
                        (x + 0.55, top - 0.04),
                    ]
                )
                .extrude(11.8)
                .translate((0, 0, z - 5.90))
            )
        tray += key
    return tray


def create(archive):
    body, lever, clip = source(archive)
    case = (body + cover() + clip.translate((0, LIFT, 0))).simplify(0.000001)
    return case, lever, drawer().simplify(0.000001)


def print_parts(assembly):
    case, lever, tray = assembly
    # Keep the original print-in-place parts as a single print object.
    wallet = tm.util.concatenate([mesh(case), mesh(lever)])
    slide = mesh(tray.rotate((90, 0, 0)))
    for m, center in ((wallet, [128, 64]), (slide, [128, 141])):
        m.apply_translation([*(center - m.bounds.mean(axis=0)[:2]), -m.bounds[0, 2]])
    return {"Cascade MOO5 body and lever": wallet, "MOO5 drawer 50x88": slide}


def save(assembly, folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    parts = print_parts(assembly)
    plate = tm.Scene()
    for n, (k, p) in enumerate(parts.items(), 1):
        dest = folder / f"{n:02d} {k}.stl"
        p.export(dest)
        reread = tm.load(dest)
        print(k, p.extents.round(3), "mm", p.volume.round(2), "mm^3")
        assert reread.is_volume and len(reread.split(only_watertight=False)) == (
            2 if n == 1 else 1
        )
        plate.add_geometry(p, node_name=k, geom_name=k)
    plate.export(folder / "Cascade MOO5 print plate.3mf")


if __name__ == "__main__":
    save(create(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else ".")
