"""Cut the saved Wildflower Garden design into the tested Level paddle shells."""

import re
import sys
from pathlib import Path
from xml.etree.ElementTree import parse

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
SWING = HERE.parent
ART = SWING.parent / "engraved"
sys.path.insert(0, str(ART / "garden"))

from cut import carve, save, stock_shell
from garden import clean, lower, upper
from project import project

PROJECT = HERE / "W1-P1S-Garden-Paddle.3mf"


def lettering():
    # artwork.svg_path writes closed, straight segments in the SVG's Y-down frame.
    path = parse(ART / "Wildflowers.svg").find("{*}path")
    assert path.get("fill-rule") == "evenodd"
    loops = []
    for ring in re.findall(r"M([^Z]+)Z", path.get("d")):
        xy = np.fromstring(ring.replace(",", " "), sep=" ").reshape(-1, 2)
        loops.append(sh.LinearRing(xy * [1, -1]))
    text = sh.build_area(sh.MultiLineString(loops))
    assert text.is_valid and sh.get_num_interior_rings(sh.get_parts(text)).sum() + len(
        text.geoms
    ) == len(loops)
    return text


def shell(name, cache):
    stock, bed = stock_shell(name, SWING, "W1-Swing.3mf")
    lid = name == "Lid"
    art = clean(upper(paddle=True) if lid else lower())
    if lid:
        for sign in (-1, 1):
            pivot = sh.box(sign * 12.38, 77.33, sign * 20.65, 92.87)
            assert art.distance(pivot) > 1.8
    else:
        assert art.distance(sh.box(-9, 45.65, 9, 61.35)) > 1.8
    mesh, region = carve(name, stock, art, lettering() if lid else None)
    save(name, cache, mesh, region, bed, HERE / f"W1-Garden-Paddle-{name}.3mf")
    mesh.export(cache / f"{name}.stl")


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    cache.mkdir(parents=True, exist_ok=True)
    if "--project-only" not in sys.argv:
        for body in ("Cradle", "Lid"):
            shell(body, cache)
    project(
        cache,
        source=SWING / "W1-P1S-Swing.3mf",
        output=PROJECT,
        prefix="W1-Garden-Paddle",
        title="W1 Level · Wildflower Garden · Paddle",
        parts="the W1 Level paddle case",
    )
