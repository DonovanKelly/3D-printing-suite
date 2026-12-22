"""Lighter W1 case, keeping the twin hinges, moving parts and pump datums."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "twin-hinge"))
import twin

NAME = "W1-Slim"
WALL = 1.8
INSET = round(2.5 - WALL, 4)
DROP = 0.8
LIFT = 1.0
# Outside lid stations, in assembly coordinates. Retain material at the
# pocket corners, pull in the upper shoulder, and meet the belt at z = 90.
CAP = [
    ("Crown", 12.6),
    ("Height-6", 12.3),
    ("Height-16", 10.2),
    ("Height-25", 4.9),
    ("Height-37", 1.2),
    ("Height-48", 0),
]


class SlimCase(twin.TwinCase):
    def profile(self, name, z, dr, inner, span="Land"):
        if name.startswith("Lid outside "):
            z, dr = CAP[int(name.split()[-1]) - 1]
        elif name == "Cradle outside 1":
            # Floor is also the pump seat datum. Raise only its underside.
            z, dr = LIFT, 19.2
        super().profile(name, z, dr, inner, span)


def case():
    c = twin.case(SlimCase)
    params = {"Wall": f"{WALL} mm", "Crown": f"Height+{4.5 - DROP:g}"}
    for step in c.steps:
        p = step["params"]
        name = p.get("name")
        if step["command"] == "parameters.add" and name in params:
            p["expression"] = params[name]
        # The kernel selects edges and print faces by absolute points.
        if name in ("Cradle seam", "Lid seam"):
            p["edges"][0][0] -= INSET
        elif name == "Comfort grip":
            for point in p["edges"]:
                point[2] -= DROP
        elif name in ("Round top of toe", "Toe root"):
            p["edges"][0][1] += INSET
        elif step["command"] == "body.print_face":
            if p["body"] == "Cradle":
                p["point"][2] += LIFT
            elif p["body"] in ("Lid", "Handle"):
                p["point"][2] -= DROP
            else:
                p["point"][1] += INSET
    return c


if __name__ == "__main__":
    twin.export(case(), HERE, NAME)
