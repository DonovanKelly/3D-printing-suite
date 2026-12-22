"""Four curved locating tongues inside the Slim W1 seam. Dimensions in mm."""

import sys
from math import cos, radians, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "slim"))
import slim

NAME = "W1-Nested"
SEAM = 68.0
TRACK = 57.7
MID = 71.0
ARC = 6.0
HALF = 1.1
HEIGHT = 2.2
ROUND = 0.8
CLEARANCE = 0.20
REAR_ALLOWANCE = 0.10
RELIEF = 0.4
LEAD = 0.30
CORNERS = [
    ("Front left", -1, -1),
    ("Front right", 1, -1),
    ("Rear left", -1, 1),
    ("Rear right", 1, 1),
]


def point(sx, sy, radius, angle, tangent=0):
    a = radians(angle)
    x = sx * (18 + radius * cos(a) - tangent * sin(a))
    y = sy * (radius * sin(a) + tangent * cos(a))
    return [round(x, 9), round(y, 9)]


def pad_section(c, name, z, inner, sx, sy):
    c.draw(name, "XY", z)

    def arc(r):
        return [point(sx, sy, r, a) for a in (MID - 10, MID, MID + 10)]

    a, b, d = arc(59.7)
    e, f, g = arc(inner)
    c.arc(a, b, d)
    c.line(d, g)
    c.arc(g, f, e)
    c.line(e, a)
    c.finish()
    return {"sketch": name}


def pad(c, label, body, sx, sy, seam=SEAM):
    # In both print orientations the pad grows from the inside wall towards
    # the seam. The ramp is steeper than 45 degrees to avoid support inside.
    sign, depth = (-1, 3.8) if body == "Cradle" else (1, 1.4)
    end = seam + sign * depth
    name = label + " " + body
    foot = pad_section(c, name + " foot", end + sign * 4.6, 59.25, sx, sy)
    crest = pad_section(c, name + " rim", end, 55.0, sx, sy)
    c.add(
        "solid.loft", name=name + " ramp", sections=[foot, crest], operation="join", targets=[body]
    )
    c.add(
        "solid.extrude",
        name=name + " land",
        sketch=crest["sketch"],
        distance=depth,
        direction="positive" if sign == -1 else "negative",
        operation="join",
        targets=[body],
    )


def track(c, label, body, sx, sy, gap, seam=SEAM):
    # The same circular centreline gives a constant-width fit along both
    # curved faces and around the ends that take tangential load.
    socket = body == "Cradle"
    # The back tongues sweep inwards as they leave the sockets. Widen only
    # the inside of those two pockets, keeping the same outer locating face.
    extra = REAR_ALLOWANCE if socket and sy > 0 else 0
    radius = TRACK - extra / 2
    r = HALF + (gap if socket else 0) + extra / 2
    bottom = seam - HEIGHT - (RELIEF if socket else 0)
    name = label + (" socket" if socket else " tongue")
    c.draw(name + " profile", "XY", bottom)

    def p(a, dr, t=0):
        return point(sx, sy, radius + dr, MID + a, t)

    c.arc(p(-ARC, r), p(0, r), p(ARC, r))
    c.arc(p(ARC, r), p(ARC, 0, r), p(ARC, -r))
    c.arc(p(ARC, -r), p(0, -r), p(-ARC, -r))
    c.arc(p(-ARC, -r), p(-ARC, 0, -r), p(-ARC, r))
    c.extrude(name, seam - bottom + 0.3, body, "cut" if socket else "join")
    if socket:
        c.add(
            "solid.chamfer",
            name=label + " mouth",
            body=body,
            distance=LEAD,
            edges=[[*p(0, r), seam]],
        )
    else:
        c.add(
            "solid.fillet",
            name=label + " nose",
            body=body,
            radius=ROUND,
            edges=[[*p(0, r), bottom]],
        )


def add_rim(c, gap=CLEARANCE, seam=SEAM):
    # Fit the rim after trimming the hinge webs and before marking print faces.
    start = next(i for i, step in enumerate(c.steps) if step["command"] == "appearance.assign")
    finishing = c.steps[start:]
    c.steps = c.steps[:start]
    for body in ("Cradle", "Lid"):
        for label, sx, sy in CORNERS:
            pad(c, label, body, sx, sy, seam)
            track(c, label, body, sx, sy, gap, seam)
    c.steps.extend(finishing)
    return c


def case(gap=CLEARANCE):
    return add_rim(slim.case(), gap)


if __name__ == "__main__":
    slim.twin.export(case(), HERE, NAME)
