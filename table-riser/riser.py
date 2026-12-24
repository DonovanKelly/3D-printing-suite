"""Revolve the radial section of a hollow table riser. All lengths are in mm."""

from pathlib import Path

import cadquery as cq


FOOT = 23.0
CLEARANCE = 0.50  # Per side, with the foot centered.
LIFT = 57.15
DEPTH = 16.2
WALL = 1.50
BASE = 34.0
OPENING = 16.0  # Hole through the ledge.


def profile():
    """Trace the outside from the floor up, then return along the inside."""
    bore = FOOT / 2 + CLEARANCE
    outer = bore + WALL
    rim = LIFT + DEPTH
    base = BASE / 2
    hole = OPENING / 2
    return [
        (base - 0.2, 0),
        (base, 0.2),
        (base, 1.26),
        (outer, 8.55),
        (outer, rim - 0.25),
        (outer - 0.25, rim),
        (bore + 0.6, rim),
        (bore, rim - 0.6),
        (bore, LIFT),
        (hole, LIFT),
        (hole, LIFT - 1.35),
        # The slope supports the ledge as the printer builds it inward.
        (bore, LIFT - 6.75),
        (bore, 7.74),
        (base - 3, 1.26),
        (base - 3, 0.2),
        (base - 2.8, 0),
    ]


def riser():
    return cq.Workplane("XZ").polyline(profile()).close().revolve()


if __name__ == "__main__":
    riser().export(str(Path(__file__).with_name("riser.step")))
