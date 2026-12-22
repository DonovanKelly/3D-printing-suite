"""Optional low-material test of the actual lower guide and spring."""

import sys
from pathlib import Path

import trimesh as tm

from build import DEPTH, GAP, LIFT, LIP, TRAVEL, box, cover, drawer, mesh, xz


def sample():
    shell = cover() ^ box(-31, 31, 0, LIFT + 0.1, 0, 10.6)
    # Reproduce the flat inner bearing face and the clearance at the
    # second rail. Bring that rail closer for a short, fast test.
    shell += xz(
        [(-26.75, 0), (26.75, 0), (30, 3.25), (30, 10.6), (-30, 10.6), (-30, 3.25)],
        -1.3,
        0,
    )
    shell += box(-29.5, 30, 0, DEPTH, 8.8 + GAP, 10.6)
    tongue = drawer() ^ box(-30, 30, 0, DEPTH, 0, 8.8)
    tongue += box(29.3, 36, GAP, LIP, 3.0, 8.8)
    tongue += box(33.9, 36, GAP, LIP + 1.4, 3.0, 8.8)
    assert (shell ^ tongue).volume() < 0.0001
    assert (shell ^ tongue.translate((TRAVEL, 0, 0))).volume() < 0.0001
    assert (shell ^ tongue.translate((TRAVEL + 0.1, 0, 0))).volume() > 0.01
    plate = tm.Scene()
    for tag, part, y in [
        ("Short guide", shell, 119),
        ("Spring", tongue.rotate((90, 0, 0)), 137),
    ]:
        p = mesh(part)
        assert len(p.split(only_watertight=False)) == 1
        p.apply_translation(
            [
                128 - p.bounds.mean(axis=0)[0],
                y - p.bounds.mean(axis=0)[1],
                -p.bounds[0, 2],
            ]
        )
        plate.add_geometry(p, node_name=tag, geom_name=tag)
    return plate


if __name__ == "__main__":
    sample().export(Path(sys.argv[1]) / "Optional latch test.3mf")
