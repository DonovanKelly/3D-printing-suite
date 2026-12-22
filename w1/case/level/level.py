"""Raise the W1 hinge, interlocking seam and latch to the midplane of its two flats."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "nested"))
import nested

slim = nested.slim
NAME = "W1-Level"
BASE_Z = slim.LIFT
TOP_Z = 138 + 4.5 - slim.DROP
SEAM = round((BASE_Z + TOP_Z) / 2, 5)
RISE = round(SEAM - nested.SEAM, 5)
AXIS = (0, 68.1 - slim.INSET, SEAM)


def case():
    c = slim.case()
    # The shell belts, both hinge bearings, latch rails, bores and keeper
    # all reference Split. The upper handle and pump seats stay in place.
    for step in c.steps:
        p = step["params"]
        name = p.get("name")
        if step["command"] == "parameters.add" and name == "Split":
            p["expression"] = f"{SEAM:g} mm"
        elif name in ("Cradle seam", "Lid seam", "Round top of toe", "Toe root"):
            p["edges"][0][2] += RISE
        elif name in ("Cradle web trim", "Lid web trim", "Spring plan", "Cam plan"):
            p["offset"] += RISE
        elif name == "Clamp foot":
            p["corner"][2] += RISE
        elif step["command"] == "body.print_face" and p["body"] in ("Slide", "Clamp"):
            p["point"][2] += RISE
    return nested.add_rim(c, seam=SEAM)


if __name__ == "__main__":
    print("Split", SEAM, "mm. Depths", SEAM - BASE_Z, TOP_Z - SEAM, flush=True)
    slim.twin.export(case(), HERE, NAME)
