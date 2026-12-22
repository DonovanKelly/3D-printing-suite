"""Geometry tests. Run with the original ZIP as the only argument.
The leaf deflection is a kinematic envelope. This does not model spring
force, yield, print tolerances, card warp, friction or material fatigue.
"""

import sys

import numpy as np

from build import GAP, LIFT, SKIN, TRAVEL, WELL, box, cover, create, mesh, source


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
    for angle in np.arange(0, 30.01, 0.5):
        pivot = (
            lever.translate((-18.7, 0, -9.7))
            .rotate((0, angle, 0))
            .translate((18.7, 0, 9.7))
        )
        clear(body, pivot)
        assert pivot.bounding_box()[4] < GAP
    print("61 ejector poses clear, 0 to 30 degrees")
    # Check the requested dimensions independently of the model constants.
    assert np.allclose(WELL, (-26.7, 24.3, 6.4, 95.4))
    # Two MOO business cards of 0.45 mm each, square corners. Use the entire
    # swept volume, including both rest positions, to test against housing.
    for i in range(2):
        y = GAP + SKIN + i * 0.45
        card = box(-26.2, 23.8, y, y + 0.45, 6.9, 94.9)
        sweep = box(-26.2, 23.8 + TRAVEL, y, y + 0.45, 6.9, 94.9)
        clear(card, tray)
        clear(sweep, body)
        clear(sweep, lever)
    print("Two 50 x 88 x 0.45 mm cards clear the full path")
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
