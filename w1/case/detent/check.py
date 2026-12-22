"""Sample the retrofit on the current rails. This is a kinematic check only."""

import numpy as np
import shapely as sh
import trimesh as tm
from build import BACK, CAM_X, FRONT, HERE, NAME, ROOT
from trimesh.collision import CollisionManager
from trimesh.transformations import rotation_matrix
from trimesh.transformations import translation_matrix as shift

from hardware import PIVOT, fasteners

STOP = sh.box(-28.5, -1, -25, 10.6)
LENGTH = ROOT - CAM_X
MID = (BACK + FRONT) / 2


def bend(points, pull):
    """Trial tip displacement, using the end-loaded cantilever shape in plan.

    Input and output use positive t toward the front. Use the tangent to
    continue through the end shoe. Cross sections rotate with the spring.
    """
    x, t = points.T
    p = np.clip((ROOT - x) / LENGTH, 0, 1)
    v = p * p * (3 - p) / 2 * pull
    angle = (3 * p - 1.5 * p * p) * pull / LENGTH
    v += np.maximum(0, CAM_X - x) * angle
    return np.column_stack((x + (t - MID) * np.sin(angle), MID + v + (t - MID) * np.cos(angle)))


def ramp(clamp):
    # Include all facets at the rounded tip down to its tangent points.
    # The straight beam behind the ramp is recessed. Stop the convex
    # projection at the tangent where the opening flank meets the beam
    # so the re-entrant corner stays clear of the existing stop.
    vertices = clamp.vertices
    tip = vertices[(vertices[:, 0] <= -27.651) & (vertices[:, 2] >= 49.5)]
    plan = sh.MultiPoint(tip[:, :2] * [1, -1] - [0, 61.5]).convex_hull
    assert abs(plan.bounds[2] + 27.6513964) < 0.001
    return np.array(plan.exterior.coords)


def lift(toe, dx, slack=0):
    def clear(d):
        return not sh.Polygon(bend(toe, d) + [dx, slack]).intersects(STOP)

    if clear(0):
        return 0
    lo, hi = 0, 2.5
    assert clear(hi)
    for _ in range(16):
        mid = (lo + hi) * 0.5
        if clear(mid):
            hi = mid
        else:
            lo = mid
    return hi


def flexed(mesh, d):
    # Apply the deflection to the leaf and raised toe only. This displacement
    # field tests the envelope, without predicting spring force or durability.
    trial = mesh.copy()
    points = trial.vertices
    free = (points[:, 0] < ROOT) & (points[:, 1] < -70.1)
    x, t = bend(points[free, :2] * [1, -1] - [0, 61.5], d).T
    points[free, 0] = x
    points[free, 1] = -61.5 - t
    return trial


def scene(*meshes):
    result = CollisionManager()
    for i, m in enumerate(meshes):
        result.add_object(str(i), m)
    return result


def coupon_fit(base_clamp):
    # Put the standalone P1S mesh back in the coordinate system of the
    # original 00 test. These parts are printed separately and at different
    # mesh resolutions from the complete-case CAD export.
    test = tm.load_scene(HERE.parent / "parts" / "Slide-test.3mf").geometry
    bottom = test["Cradle rail"].copy().apply_translation([-128, -161.55, 45])
    top = test["Lid rail"].copy().apply_translation([-128, -131, 0])
    top.apply_transform(rotation_matrix(np.pi, [1, 0, 0])).apply_translation([0, -58.75, 85])
    assert np.allclose(bottom.bounds, [[-30, -72.1, 45], [30, -49, 77.25]], atol=0.002)
    assert np.allclose(top.bounds, [[-30, -68.5, 68], [30, -49, 85]], atol=0.002)
    c = tm.load(HERE / "W1-P1S-07-Snap-Clamp.3mf", force="mesh")
    assert c.is_volume and c.body_count == 1
    c.apply_translation([-146.575, -197.45, 45.6])
    assert np.allclose(c.bounds, base_clamp.bounds, atol=0.001)
    assert c.bounds[0, 2] - bottom.bounds[0, 2] > 0.59
    rail = scene(bottom, top)
    path = ramp(c)
    lift_peak = 0
    for dx in np.linspace(-0.38, 27.58, 281):
        t = shift([dx, 0, 0])
        pull = lift(path, dx)
        lift_peak = max(lift_peak, pull)
        bent = flexed(c, pull + 0.025) if pull else c
        assert not rail.in_collision_single(bent, transform=t), dx
    print("P1S clamp and both original 00 rails passed the sweep. Lift", round(lift_peak, 3), "mm.")


def main():
    orig = tm.load_scene(HERE.parent / "W1-Case.3mf").geometry
    parts = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    for k, m in parts.items():
        assert m.is_volume and m.body_count == 1
        if k != "Clamp":
            assert np.array_equal(orig[k].vertices, m.vertices) and np.array_equal(
                orig[k].faces, m.faces
            )
    print("Only the clamp changed.")
    c, slide, base, top = [parts[k] for k in ("Clamp", "Slide", "Cradle", "Lid")]
    coupon_fit(c)
    toe = ramp(c)
    assert abs(toe[:, 1].min() - 9.25) < 0.03
    assert not c.intersection(slide, engine="manifold").volume > 0.0001
    for head in (6.0, 6.72):
        bolts = [m for k, m in fasteners(head) if k == "Slide screw"]
        nuts = [m for k, m in fasteners(head) if k == "Slide nut"]
        # Shift nuts just clear of the coincident seating plane.
        test = scene(slide, c)
        for bolt in bolts:
            assert not test.in_collision_single(bolt)
        for n in nuts:
            assert not test.in_collision_single(n, transform=shift([0, 0.02, 0]))
    # Jaw first. Hold it 0.02 mm forward of the common face during the lift.
    feed = scene(base, slide.copy().apply_translation([0, -0.02, 0]))
    clamp = scene(tm.util.concatenate([c, *nuts]))
    for dz in np.linspace(-35, 0, 141):
        clamp.set_transform("0", shift([0, 0, dz]))
        assert not feed.in_collision_other(clamp), dz
    print("Clamp, nuts and slide clear during assembly.")
    # Estimate the travel window even if the whole slider shifts toward or
    # away from the front. The clearance offsets are sensitivity trials.
    for slack in (-0.3, 0, 0.4):
        x = np.arange(-0.4, 27.601, 0.025)
        d = np.array([lift(toe, u, slack) for u in x])
        zone = x[d > 0]
        print(
            "Outward offset",
            slack,
            "mm. Contact from",
            round(zone.min(), 3),
            "to",
            round(zone.max(), 3),
            "mm. Peak lift",
            round(d.max(), 3),
            "mm.",
        )
        assert zone.min() > 0 and zone.max() < 9 and d.max() > 0.85 and d.max() < 1.7
        assert np.max(np.abs(np.diff(d))) < 0.05
    fixed = scene(base, top)
    slider = tm.util.concatenate([slide, *nuts, *bolts])
    rest = scene(slider)
    for dx in np.linspace(-0.39, 27.59, 281):
        t = shift([dx, 0, 0])
        pull = lift(toe, dx)
        # A touch beyond nominal tangency avoids numerical surface contact.
        bent = flexed(c, pull + 0.025) if pull else c
        assert not fixed.in_collision_single(bent, transform=t), dx
        rest.set_transform("0", t)
        assert not fixed.in_collision_other(rest), dx
        if pull:
            assert fixed.in_collision_single(c, transform=t), dx
    print("Passed carriage sweep, rear and front shells, through both end positions.")
    for dx in [-0.6, 27.8]:
        assert fixed.in_collision_single(c, transform=shift([dx, 0, 0]))
    parked = scene(c.copy().apply_translation([27.2, 0, 0]))
    lid = scene(top)
    for deg in np.arange(0, 119):
        lid.set_transform("0", rotation_matrix(np.radians(-deg), [1, 0, 0], PIVOT))
        assert not parked.in_collision_other(lid)
    # With closure play taken up, the top hook still blocks lid lift.
    locked = scene(slide.copy().apply_translation([0, 0, 0.43]))
    lid.set_transform("0", rotation_matrix(np.radians(-0.5), [1, 0, 0], PIVOT))
    assert locked.in_collision_other(lid)
    print("Passed both end stops, blocked lid lift and parked lid swing.")


if __name__ == "__main__":
    main()
