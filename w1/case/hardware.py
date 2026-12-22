"""Simplified M3 envelopes for checking and illustrating the W1 hardware.

The screw's datum is the outside flat of the head. Its nominal length
includes the countersunk head. Threads are represented by a smooth shank.
"""

from math import pi, sqrt

import trimesh as tm
from trimesh.transformations import rotation_matrix, translation_matrix

PIVOT = [0, 68.1, 68]
GRIP = [0, 8, 136.8]


def screw(length, head):
    # DIN-style head with a short cylindrical rim and 90-degree seat.
    profile = [
        (0, 0),
        (head / 2, 0),
        (head / 2, 0.1),
        (1.5, 0.1 + head / 2 - 1.5),
        (1.5, length - 0.2),
        (1.3, length),
        (0, length),
        (0, 0),
    ]
    blank = tm.creation.revolve(profile, sections=64)
    key = tm.creation.cylinder(2 / sqrt(3), 1.25, sections=6).apply_translation([0, 0, 0.425])
    return blank.difference(key, engine="manifold")


def nut():
    blank = tm.creation.cylinder(5.5 / sqrt(3), 2.4, sections=6)
    bore = tm.creation.cylinder(1.51, 3.0, sections=64)
    return blank.difference(bore, engine="manifold")


def fasteners(head=6.0):
    # Use a common 7 mm countersink. For each screw the cone seats at
    # (7 - head) / 2, less the short rim, measured from the outside face.
    # Keep the bearing surfaces one mesh chord back from analytic contact
    # so a triangle on the conical face cannot cut into a round screw head.
    inset = (7 - head) / 2 - 0.1 - 0.03
    pin, bolt, hexnut = screw(16, head), screw(8, head), nut()
    for side in (-1, 1):
        axis = rotation_matrix(-side * pi / 2, [0, 1, 0])
        # Rotate the nut so its flats face up and down in the rear slot.
        clock = rotation_matrix(pi / 6, [0, 0, 1])
        yield (
            "Pin",
            pin.copy().apply_transform(translation_matrix([side * (17.5 - inset), *PIVOT[1:]]) @ axis),
        )
        yield (
            "Hinge nut",
            hexnut.copy().apply_transform(translation_matrix([side * 12.8, *PIVOT[1:]]) @ axis @ clock),
        )
        yield (
            "Handle pin",
            screw(20, head).apply_transform(
                translation_matrix([side * (54.25 - inset), *GRIP[1:]]) @ axis
            ),
        )
        yield (
            "Pivot nut",
            hexnut.copy().apply_transform(translation_matrix([side * 49.8, *GRIP[1:]]) @ axis),
        )
    # Slide and clamp travel on the front of the cradle as a unit.
    inward = rotation_matrix(-pi / 2, [1, 0, 0])
    for x in (-19.7, -7.5):
        yield (
            "Slide screw",
            bolt.copy().apply_transform(translation_matrix([x, -72.6 + inset, 54.45]) @ inward),
        )
        yield (
            "Slide nut",
            hexnut.copy().apply_transform(translation_matrix([x, -65.9, 54.45]) @ inward),
        )
