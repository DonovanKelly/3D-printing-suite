"""W1 rear engravings. Design coordinates are millimetres viewed from behind, up is +Z."""

from pathlib import Path

import numpy as np
import shapely as sh
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely import affinity as af

HERE = Path(__file__).resolve().parent
FONTS = Path("/usr/share/fonts/opentype/urw-base35")
NAMES = ["Wildflowers", "Olive", "Moon"]
Z0 = 104.0


def bez(a, b, c, d, n=24):
    t = np.linspace(0, 1, n + 1)[:, None]
    return (
        (1 - t) ** 3 * np.array(a)
        + 3 * (1 - t) ** 2 * t * np.array(b)
        + 3 * (1 - t) * t**2 * np.array(c)
        + t**3 * np.array(d)
    )


def stem(*p, width=0.86):
    return sh.LineString(bez(*p)).buffer(width / 2, quad_segs=6)


def petal(a, b, c, d, e, f):
    return sh.Polygon(np.vstack([bez(a, b, c, d), bez(d, e, f, a)[1:]]))


def dot(x, y, r):
    return sh.Point(x, y).buffer(r, quad_segs=12)


def shift(g, x, y):
    return af.translate(g, x, y)


def rotate(g, a):
    return af.rotate(g, a, origin=(0, 0))


def mirror(g):
    return af.scale(g, -1, 1, origin=(0, 0))


def duo(g):
    return sh.union_all([g, mirror(g)])


def leaf(a, b, w=1.9, bend=0):
    a, b = np.array(a), np.array(b)
    v = b - a
    n = np.array([-v[1], v[0]]) / np.linalg.norm(v)
    return petal(
        a,
        a + 0.27 * v + (0.72 * w + bend) * n,
        b - 0.26 * v + (0.57 * w + bend) * n,
        b,
        b - 0.27 * v + (-0.48 * w + bend) * n,
        a + 0.32 * v + (-0.90 * w + bend) * n,
    ).buffer(0.1)


def daisy(x, y, r, n, angle):
    # Separate the disc from the outside ring of petals.
    base = petal((0.34, 0), (0.37, 0.18), (0.97, 0.28), (1, 0), (0.97, -0.28), (0.37, -0.18))
    base = af.scale(base, r, r * (8 / n), origin=(0, 0))
    petals = [rotate(base, angle + 360 * i / n) for i in range(n)]
    return shift(sh.union_all([*petals, dot(0, 0, 0.18 * r)]), x, y)


def heart(x, y, w):
    a = bez((0, -0.49), (-0.2, -0.23), (-0.66, 0.06), (-0.43, 0.355))
    b = bez((-0.43, 0.355), (-0.32, 0.50), (-0.1, 0.47), (0, 0.28))
    half = np.concatenate([a, b[1:]])
    return shift(sh.Polygon(w * np.vstack([half, half[::-1] * [-1, 1]])), x, y)


class Outline(BasePen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.polys = []

    def _moveTo(self, p):
        self.points = [p]

    def _lineTo(self, p):
        self.points.append(p)

    def _curveToOne(self, p, q, r):
        self.points.extend(bez(self.points[-1], p, q, r, n=12)[1:])

    def _closePath(self):
        self.polys.append(sh.Polygon(self.points).buffer(0))


def text(string, font, width, y, track=35, extra=0.075):
    f = TTFont(FONTS / (font + ".otf"))
    glyphs = f.getGlyphSet()
    cmap = f.getBestCmap()
    x = 0
    gs = []
    for ch in string:
        g = glyphs[cmap[ord(ch)]]
        pen = Outline(glyphs)
        g.draw(pen)
        shape = sh.Polygon()
        for poly in pen.polys:
            shape = shape.symmetric_difference(poly)
        if not shape.is_empty:
            gs.append(shift(shape, x, 0))
        x += g.width + track
    f.close()
    label = sh.union_all(gs)
    l, b, r, t = label.bounds
    s = width / (r - l)
    return shift(
        af.scale(shift(label, -(l + r) / 2, -(b + t) / 2), s, s, origin=(0, 0)), 0, y
    ).buffer(extra, quad_segs=4)


def wildflowers():
    sprig = sh.union_all(
        [
            stem((-28, -12), (-37, -10), (-42, -4), (-41, 5.4)),
            stem((-32.8, -10.3), (-42.6, -9.8), (-48, -8), (-49.5, -3.1), width=0.78),
            stem((-39.7, -4), (-38, 0), (-34.8, 1.4), (-34.5, 6.9), width=0.78),
            leaf((-40.8, 0.4), (-45.7, 4.3), 2.05, 0.51),
            leaf((-36, -8.5), (-31.4, -1.2), 2.5, 0.75),
            leaf((-37.5, -9.9), (-45.4, -12.8), 2.0, 0.5),
            leaf((-35.5, 2.5), (-31, 5), 1.65, -0.4),
            leaf((-42, -8.7), (-44.2, -3), 1.86, 0.2),
            leaf((-46.6, -7.6), (-52.7, -6.3), 2, 0.25),
            leaf((-37.4, -0.2), (-37.3, 4.8), 1.42, 0.20),
            daisy(-41, 10, 5.95, 8, -89),
            daisy(-49.55, 0, 3.95, 6, 32),
            leaf((-34.6, 6), (-33, 10.1), 2.2, 0.1),
            dot(-50.3, 7.4, 0.73),
            dot(-30.6, 11.5, 0.65),
            dot(-46.8, 15, 0.57),
            dot(-48.2, -11.3, 0.61),
        ]
    )
    return [duo(sprig), duo(leaf((-3.2, 14.65), (-8.2, 15.7), 1.35)), heart(0, 14.95, 4.1)]


def olive():
    # One climbing branch with alternating tapered leaves and small olives.
    half = [
        stem((-4, -15), (-19, -16.7), (-40, -12.9), (-42, -4.2)),
        stem((-42, -4.2), (-44.6, 5.8), (-35, 12.8), (-25.8, 14.35)),
        leaf((-10.5, -15.16), (-18, -12.53), 1.85, -0.21),
        leaf((-15, -14.9), (-23, -17.35), 1.94, -0.54),
        leaf((-21, -14.35), (-28.7, -10.5), 2.1, -0.55),
        leaf((-26.5, -13.4), (-36, -13.85), 2.23, -0.65),
        leaf((-33, -11.4), (-37.3, -5.2), 2.2, 0.08),
        leaf((-37.8, -9.15), (-46.6, -9.12), 2.42, -0.65),
        leaf((-41.45, -5.32), (-50.1, -3.25), 2.61, 0.42),
        leaf((-42.55, -1.53), (-37.06, 4.1), 2.44, -0.4),
        leaf((-42.33, 0.37), (-46.65, 8.24), 2.43, -0.3),
        leaf((-40.3, 5.7), (-33.2, 6.8), 2.33, 0.4),
        leaf((-37.19, 9.0), (-37.78, 16.35), 2.35, 0.7),
        leaf((-33.5, 11.6), (-25, 12.36), 1.88, -0.6),
        leaf((-31.5, 12.7), (-26.45, 17.75), 1.92, -0.31),
        leaf((-26.45, 14.22), (-18.7, 15.45), 1.88, 0.2),
        dot(-39.4, -3.5, 1.19),
        dot(-32.15, -8.6, 1),
        dot(-40.84, 10.4, 1.19),
        dot(-45.9, 0.45, 1.02),
        dot(-42.5, 13.3, 0.58),
        dot(-32.7, 16.1, 0.75),
        dot(-14.95, 15.7, 0.78),
        dot(-2.8, 15.45, 0.71),
    ]
    return [duo(sh.union_all(half)), heart(0, -15.25, 4.8), dot(0, 15.45, 1.2)]


def star(x, y, h, w=None):
    w = w or h * 0.77
    p = bez((0, h), (0.15 * w, 0.22 * h), (0.23 * w, 0.15 * h), (w, 0))
    return shift(
        sh.Polygon(np.vstack([p, p[::-1] * [1, -1], -p, p[::-1] * [-1, 1]])).buffer(0.14), x, y
    )


def moon():
    cres = dot(0, 0, 10.35).difference(dot(4.8, 2.8, 9.38))
    cres = shift(rotate(cres, -6), -40, 2.0)
    return [
        cres,
        star(-37.8, 3.0, 4.25),
        star(-32.3, 8.9, 1.76),
        dot(-41.7, 14.9, 0.9),
        star(-52.4, 11.8, 2.8),
        dot(-54.2, 3.8, 0.72),
        dot(-34.3, -2.8, 0.81),
        star(-46.8, -10.45, 2.67),
        dot(-51.7, -7.26, 0.68),
        star(40.9, 5.7, 7.6),
        star(50.4, -2.75, 4.7),
        star(34.1, -3.1, 3.68),
        star(51.7, 11.1, 2.26),
        star(43.7, -8.9, 2.23),
        dot(48.85, 7.85, 1.02),
        dot(32.2, 8.3, 0.84),
        dot(44.5, -1.7, 0.77),
        dot(37.6, -9.6, 0.69),
        star(0, 15.65, 2.78),
        duo(stem((4, 15.55), (9, 15.7), (16.9, 15.3), (21, 14.55), width=0.69)),
        duo(dot(23.6, 14.06, 0.69)),
        duo(stem((4, -14.3), (14.1, -15.51), (27, -13.0), (34.5, -10.9), width=0.76)),
        duo(dot(1.42, -14.25, 0.74)),
    ]


def design(key, name, number):
    motif, face, ink, spacing = {
        "Wildflowers": (wildflowers, "URWBookman-DemiItalic", 0.068, 28),
        "Olive": (olive, "P052-Bold", 0.125, 27),
        "Moon": (moon, "URWGothic-Demi", 0.063, 30),
    }[key]
    top = text(name, face, 55, 5.45, spacing, ink)
    lower = text(number, "NimbusSans-Regular", 49, -6.24, 61, 0.1)
    parts = motif()
    art = (
        sh.union_all([top, lower, *parts])
        .buffer(0.12, quad_segs=3)
        .buffer(-0.12, quad_segs=3)
        .simplify(0.022)
    )
    print(
        key,
        "name",
        np.round(top.bounds, 2),
        "digits",
        np.round(lower.bounds, 2),
        "art",
        np.round(art.bounds, 2),
        "islands",
        len(art.geoms),
    )
    assert art.is_valid and top.distance(lower) > 1.0
    return art


def svg_path(art):
    return " ".join(
        "M" + " ".join(f"{x:.4f},{-y:.4f}" for x, y in list(r.coords)[:-1]) + "Z"
        for p in art.geoms
        for r in [p.exterior, *p.interiors]
    )


def export(art, key, root):
    d = svg_path(art)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="116mm" height="40mm" viewBox="-58 -20 116 40"><path fill-rule="evenodd" d="{d}"/></svg>'
    (root / f"{key}.svg").write_text(svg)
    return d
