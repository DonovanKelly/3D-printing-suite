"""Geometry tests. Run with the original ZIP as the only argument.
The leaf deflection is a kinematic envelope. This does not model spring
force, yield, print tolerances, card warp, friction or material fatigue.
"""

import sys

import numpy as np

from build import (
    COUNT,
    GAP,
    LIFT,
    RIM,
    SKIN,
    TRAVEL,
    WELL,
    box,
    cover,
    create,
    mesh,
    rounded,
    source,
    xz,
)


def clear(a, b):
    v = (a ^ b).volume()
    assert v < 1.0e-6, ("overlap", v, (a ^ b).bounding_box())


def stress_pose(leaf, delta):
    # End-loaded cantilever, loaded at the right edge of the tooth.
    # Use the tangent to extend the shape past that load point.
    def bend(p):
        p = np.array(p)
        x, _, z = p.T
        mask = (x >= -24.0001) & (x < -7.91) & (z <= 3.78)
        t = (-7.91 - x[mask]) / (20.0 - 7.91)
        z[mask] += delta * np.where(
            t < 1.0, 0.5 * t**2 * (3.0 - t), 1.0 + 1.5 * (t - 1)
        )
        return p

    return leaf.warp_batch(bend)


def ejector_heights(lever):
    """Upper supporting envelope of each step through 40 degrees of rotation.
    Test with flat cards centered over the steps. The 0.05 mm offset avoids
    coincident faces in collision checks. No friction or return force model.
    """
    steps = []
    for n in range(6):
        y = -3.30 - n
        band = mesh(lever ^ box(-40, 40, y - 0.38, y + 0.38, -1, 25))
        dx, dz = band.vertices[:, 0] - 18.7, band.vertices[:, 2] - 9.7
        t = np.radians(np.arange(81) / 2)[:, None]
        steps.append(9.75 + (-dx * np.sin(t) + dz * np.cos(t)).max(axis=1))
    return np.array(steps).T


def check(archive):
    body, lever, tray = create(archive)
    stock, src, clip = source(archive)
    for p in (body, lever, tray):
        assert mesh(p).is_volume and len(p.decompose()) == 1
    assert (stock - body).volume() < 0.0001
    assert (clip.translate((0, LIFT, 0)) - body).volume() < 0.0001
    assert (src - lever).volume() + (lever - src).volume() < 0.0001
    # The translating clip touches its new seat only along the root.
    joined = cover() ^ clip.translate((0, LIFT, 0))
    assert joined.bounding_box()[3] < -25.99 and joined.volume() > 90.0
    print("Original ejector, card cavity and clip retained")
    # Model six individual flat credit cards, one in each 1 mm lever band.
    # This checks available space, not spring preload or card-to-card friction.
    credit_cards = []
    for n in range(6):
        y = -3.30 - n
        card = xz(rounded(-26.99, 26.99, 17.25, 102.85, 3.18), y - 0.38, y + 0.38)
        clear(body, card)
        clear(lever, card)
        clear(tray, card)
        for other in credit_cards:
            clear(card, other)
        credit_cards.append(card)
    print("Six 53.98 x 85.60 x 0.76 mm credit cards clear the original compartment")
    # The original spring tips narrow the 55 mm slot to 53 mm at the exit.
    # A 53.98 mm card needs 0.49 mm of deflection at each side. Verify
    # that the entire added housing stays clear, and that the only contact on
    # ejection is confined to the unchanged tips. Do not infer spring forces.
    channel = box(-26.99, 26.99, -8.68, -2.92, 17.25, 130)
    contacts = body ^ channel
    before = stock ^ channel
    assert (contacts - before).volume() + (before - contacts).volume() < 1.0e-5
    assert len(contacts.decompose()) == 2
    for tip in contacts.decompose():
        lo, _, z0, hi, _, z1 = tip.bounding_box()
        assert z0 > 101.6 and z1 < 103.25
        assert lo >= 26.499 or hi <= -26.499
        assert abs((hi - lo) - 0.49) < 0.001

    heights = ejector_heights(lever)

    # Approximate the flex of the original lips, with a small running
    # clearance. This deformation is only used for checking ejection.
    # The printable body retains its exact original tab geometry.
    def opened_lips(points):
        out = np.array(points)
        x, y, z = out.T
        tip = np.clip((z - 95.5) / 6.1, 0, 1) * np.clip((np.abs(x) - 19) / 7, 0, 1)
        x += np.sign(x) * 0.53 * tip * np.clip(-y / 2.5, 0, 1)
        return out

    flexed = body.warp_batch(opened_lips)
    clear(flexed, channel)
    for j, row in enumerate(heights):
        angle = 0.5 * j
        pivot = (
            lever.translate((-18.7, 0, -9.7))
            .rotate((0, angle, 0))
            .translate((18.7, 0, 9.7))
        )
        clear(body, pivot)
        assert pivot.bounding_box()[4] < GAP
        for card, h in zip(credit_cards, row):
            posed = card.translate((0, 0, h - 17.25))
            clear(flexed, posed)
            clear(pivot, posed)
    print(
        "Six credit cards checked at 81 poses. The original retaining tips must flex 0.49 mm per side."
    )
    # Check the requested dimensions independently of the model constants.
    assert np.allclose(WELL, (-26.7, 24.3, 6.4, 95.4))
    assert COUNT == 5 and np.isclose(RIM, 2.40)
    # Five MOO business cards of 0.45 mm each, square corners. Use the entire
    # swept volume, including both rest positions, to test against housing.
    for i in range(5):
        y = GAP + SKIN + i * 0.45
        card = box(-26.2, 23.8, y, y + 0.45, 6.9, 94.9)
        sweep = box(-26.2, 23.8 + TRAVEL, y, y + 0.45, 6.9, 94.9)
        clear(card, tray)
        clear(sweep, body)
        clear(sweep, lever)
        for credit in credit_cards:
            clear(credit, sweep)
    print(
        "Five 50 x 88 x 0.45 mm cards clear the full path with six credit cards loaded"
    )
    # At rest there is no preload. During insertion and operation, the
    # only contact should be between the cam surfaces and the tooth.
    for dx in (0, TRAVEL):
        clear(body, tray.translate((dx, 0, 0)))
    assert (body ^ tray.translate((TRAVEL + 0.10, 0, 0))).volume() > 0.01
    assert (body ^ tray.translate((2.0, 0, 0))).volume() > 0.01
    spring = stress_pose(tray, 0.74)
    # Check displacement at free end against the slit opening.
    assert 0.74 * (1.0 + 1.5 * 4.0 / 12.09) < 1.35
    counts = [0, 0]
    for dx in np.arange(0, 60.01, 0.25):
        d = tray.translate((dx, 0, 0))
        clash = body ^ d
        if clash.volume() > 1.0e-6:
            x, _y, _z, xx, _yy, zz = clash.bounding_box()
            assert x >= dx - 23.21 and xx <= dx - 19.99 and zz <= 2.101
            counts[int(dx > TRAVEL)] += 1
            clear(body, spring.translate((dx, 0, 0)))
        clear(lever, d)
    assert min(counts) > 0
    print(
        "241 drawer positions including insertion. Only the flexible tooth needs to deflect."
    )
    print("Free at both ends. Fixed stop engages at", TRAVEL, "mm.")


if __name__ == "__main__":
    check(sys.argv[1])
