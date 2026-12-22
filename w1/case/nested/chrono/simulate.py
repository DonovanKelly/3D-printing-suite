"""Reduced-order tests for the nested W1. All Chrono bodies use SI units.

Run with Project Chrono 10, NumPy and the bundled inputs.json. Drawings,
slicer outputs and user-facing results use mm and grams.
"""

import json
from itertools import pairwise
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt
from pathlib import Path

import numpy as np
import pychrono.core as ch
from pychrono import fea

HERE = Path(__file__).resolve().parent
V = ch.ChVector3d
G = 9.80665
PUMP = 272.155
AXIS = np.array([0.0, 67.4, 68.0])
DATA = json.loads((HERE / "inputs.json").read_text())


def combine(parts):
    """Lump masses about parallel axes (g, mm, g mm²)."""
    m, p, j = zip(*parts)
    center = np.average(p, weights=m, axis=0)
    variation = np.sum(np.asarray(m)[:, None] * (np.asarray(p) - center) ** 2, axis=0)
    return sum(m), center, np.sum(j, axis=0) + variation.sum() - variation


def components(profile, data=DATA):
    group = {"lid": [], "base": [], "latch": []}
    for key, value in data["profiles"][profile].items():
        name = "base" if key == "Cradle" else "lid" if key in ("Lid", "Handle") else "latch"
        group[name].append((value["g"], value["center"], value["inertia"]))
    for name, value in data["hardware"]:
        group[name].append((value["g"], value["center"], value["inertia"]))
    return {name: combine(entries) for name, entries in group.items()}


def body(system, m, p, j):
    b = ch.ChBody()
    b.SetPos(V(*[float(x) * 0.001 for x in p]))
    b.SetInertiaXX(V(*[float(x) * 1e-9 for x in j]))
    b.SetMass(m * 0.001)
    system.AddBody(b)
    return b, b.AddAccumulator()


def system(gravity=False):
    s = ch.ChSystemSMC()
    s.SetGravitationalAcceleration(V(0, 0, -G if gravity else 0))
    return s


def rotor(mass, pivot):
    s = system(True)
    ground = ch.ChBody()
    ground.SetFixed(True)
    s.AddBody(ground)
    b, idx = body(s, *mass)
    joint = ch.ChLinkLockRevolute()
    joint.Initialize(
        b, ground, ch.ChFramed(V(*(np.array(pivot) * 0.001)), ch.QuatFromAngleY(pi / 2))
    )
    s.AddLink(joint)
    return s, b, idx


def rotated(lid, angle, axis=AXIS):
    m, p, j = lid
    a = radians(angle)
    c, s = cos(a), sin(a)
    r = np.array([[1.0, 0, 0], [0, c, s], [0, -s, c]])
    return m, axis + r @ (p - axis), (r * r) @ j


def opened(case, count, angle, each=PUMP):
    m, p, j = case["latch"]
    # The unlocked carriage moves to its right-hand parking rail.
    parts = [case["base"], (m, p + [27.2, 0, 0], j), rotated(case["lid"], angle)]
    # Approximate each pump's inertia by a block. Static rear stability
    # depends only on mass and fore-aft position, not on that approximation.
    for sign in [-1, 1][:count]:
        sizes = np.array([70.0, 112.8, 128.6]) ** 2
        parts.append((each, [38.3 * sign, 0, 67.3], each * (sizes.sum() - sizes) / 12))
    return combine(parts)


def tipping(case, count):
    edge = DATA["foot"]

    def margin(a, each=PUMP):
        return edge - opened(case, count, a, each)[1][1]

    angles = list(range(119))
    margins = [round(margin(a), 4) for a in angles]
    onset = None
    if margins[-1] < 0:
        lo, hi = 0, 118
        for _ in range(25):
            mid = (lo + hi) / 2
            if margin(mid) > 0:
                lo = mid
            else:
                hi = mid
        onset = round(hi, 2)
    # Rigidly brace the two halves at 108 degrees. Pivot at the rear foot
    # line, disallow rotation into the table, stop at the onset of rocking.
    mass = opened(case, count, 108)
    s, b, _ = rotor(mass, [0, edge, 1])
    path = []
    dt = 0.00025
    for i in range(2001):
        theta = -degrees(b.GetRot().GetRotVec().x)
        if i % 8 == 0:
            path.append([round(i * dt, 4), round(max(0, theta), 5)])
        if theta >= 4:
            break
        s.DoStepDynamics(dt)
        if i == 0:
            alpha = -b.GetAngVelParent().x / dt
            expected = (
                -G
                * margin(108)
                * 1e-3
                / (mass[2][0] / mass[0] * 1e-6 + 1e-6 * (margin(108) ** 2 + (mass[1][2] - 1) ** 2))
            )
            assert abs(alpha - expected) < 0.01, (alpha, expected)
            if alpha <= 0:
                path.append([0.5, 0])
                break
    m0, p0, _ = opened(case, 0, 108)
    return {
        "onset": onset,
        "margin": margins,
        "alpha": round(max(0, alpha), 3),
        "trace": path,
        "marginRange": [round(margin(108, w), 2) for w in (200, 350)],
        "minLoad": round(max(0, m0 * (p0[1] - edge) / edge), 1),
    }


def swing(case, angle, drag, dt=0.00025):
    # Released with the cradle held and the carriage parked. Resist motion
    # with a bounded dry torque and a little viscous damping. No invented stop.
    mass = rotated(case["lid"], angle)
    s, b, idx = rotor(mass, AXIS)
    path = []
    limit = DATA["stop"]
    gravity = G * mass[0] * (mass[1][1] - AXIS[1]) * 1e-6
    for i in range(round(1 / dt) + 1):
        a = angle - degrees(b.GetRot().GetRotVec().x)
        if i % round(0.004 / dt) == 0:
            path.append([round(i * dt, 5), round(max(0, min(a, limit)), 3)])
        if a <= 0 or a >= limit:
            path.append([round(i * dt, 5), 0 if a <= 0 else limit])
            break
        w = b.GetAngVelParent().x
        b.EmptyAccumulator(idx)
        torque = -drag * max(-1, min(1, w / 0.05)) - 0.0015 * w
        b.AccumulateTorque(idx, V(torque, 0, 0), False)
        s.DoStepDynamics(dt)
    return {"trace": path, "torque": round(1000 * gravity, 2)}


def frame(points, widths, thickness, modulus, load_index, steps=6, fixed_ends=True):
    """In-plane Euler beams, dimensions in mm, unit point load along +Y."""
    sys = system()
    sys.SetSolver(ch.ChSolverSparseQR())
    mesh = fea.ChMesh()
    mesh.SetAutomaticGravity(False)
    sys.Add(mesh)
    builder = fea.ChBuilderBeamEuler()
    nodes = []
    for i, ((x, y), (x2, y2)) in enumerate(pairwise(points)):
        section = fea.ChBeamSectionEulerAdvanced()
        section.SetAsRectangularSection(widths[i] * 0.001, thickness * 0.001)
        section.SetYoungModulus(modulus * 1e6)
        section.SetShearModulus(modulus * 1e6 / 2.7)
        start = nodes[-1] if nodes else V(x * 0.001, y * 0.001, 0)
        builder.BuildBeam(
            mesh,
            section,
            steps,
            start,
            V(x2 * 0.001, y2 * 0.001, 0),
            V(y - y2, x2 - x, 0).GetNormalized(),
        )
        segment = list(builder.GetLastBeamNodes())
        if not nodes:
            nodes.append(segment[0])
        nodes.extend(segment[1:])
    nodes[0].SetFixed(True)
    if fixed_ends:
        nodes[-1].SetFixed(True)
    nodes[load_index].SetForce(V(0, 1, 0))
    start = np.array([[n.GetPos().x, n.GetPos().y] for n in nodes])
    sys.DoStaticLinear()
    disp = (np.array([[n.GetPos().x, n.GetPos().y] for n in nodes]) - start) * 1000
    assert np.isfinite(disp).all()
    return disp[load_index, 1], np.hstack([start * 1000, disp])


def handle(case, count, profile, modulus=2580, steps=6):
    # Raised bail. A thickness-equivalent hollow section includes dense
    # perimeter bands and skins with a sparse core, for in-plane bending.
    w, skins, fill = (0.87, 1.6, 0.15) if profile == "standard" else (1.77, 2.0, 0.12)

    def equiv(width):
        return (width**3 - (1 - fill) * (width - 2 * w) ** 3 * (1 - skins / 6.9)) ** (1 / 3)

    points = [
        (-41.5, 0),
        (-41.5, 36),
        (-35.8, 41.7),
        (0, 41.7),
        (35.8, 41.7),
        (41.5, 36),
        (41.5, 0),
    ]
    widths = [equiv(a) for a in [9, 9, 10.6, 10.6, 9, 9]]
    compliance, nodes = frame(points, widths, 6.9, modulus, steps * 3, steps)
    mass = sum(x[0] for x in case.values()) + count * PUMP
    load = mass * 0.001 * G
    nodes[:, 2:] *= load
    # Bound the effect of more compliant corners with a simply supported
    # straight grip of the full pivot span, under the same central force.
    pin = load * 83**3 / (48 * modulus * (6.9 * widths[2] ** 3 / 12))
    assert 0 < compliance * load < pin
    return {
        "load": round(load, 4),
        "mass": round(mass, 1),
        "deflection": round(compliance * load, 6),
        "straight": round(pin, 5),
        "nodes": nodes.round(6).tolist(),
    }


def leaf(modulus=2580, steps=12):
    compliance, _ = frame([(0, 0), (22.25, 0)], [1.85], 4.2, modulus, -1, steps, False)
    analytic = 4 * 22.25**3 / (modulus * 4.2 * 1.85**3)
    assert abs(compliance - analytic) < 1e-6
    return 1 / compliance


def first_contact(data=DATA):
    """First angle at which the folded lid touches z=1 with the base level."""
    _, py, pz = data.get("axis", AXIS)
    lo, hi = 108.0, 180.0
    for _ in range(45):
        a = radians((lo + hi) / 2)
        gap = pz - 1 + min(-(y - py) * sin(a) + (z - pz) * cos(a) for y, z in data["silhouette"])
        if gap > 0:
            lo = degrees(a)
        else:
            hi = degrees(a)
    return hi


def release(case, count, drag=0.008, dt=0.0001, start=108.0, data=DATA):
    """Let go at rest. Both shells can touch the table and move again.

    Each row records time, relative opening, backward cradle tilt, dy, dz,
    four normal forces, then the corresponding signed gaps in mm. Contact
    order is front foot, rear foot, near end of lid crown, far end of crown.
    """
    s = system(True)
    lower = opened({**case, "lid": (0.0, np.zeros(3), np.zeros(3))}, count, 0)
    axis = np.asarray(data.get("axis", AXIS))
    _, py, pz = axis
    upper = rotated(case["lid"], start, axis)
    # Project the bodies onto the mid-plane, suppressing lateral roll.
    lower[1][0] = upper[1][0] = 0.0
    base, k = body(s, *lower)
    top, j = body(s, *upper)
    joint = ch.ChLinkLockRevolute()
    joint.Initialize(top, base, ch.ChFramed(V(*(axis * 0.001)), ch.QuatFromAngleY(pi / 2)))
    s.AddLink(joint)
    # Both Chrono body frames start with identity rotation. Express contact
    # points relative to each body's center in the initial configuration.
    feet = []
    for side in [-1, 1]:
        point = V(0, (side * data["foot"] - lower[1][1]) * 0.001, (1 - lower[1][2]) * 0.001)
        feet.append((base, k, point))
    crown_z = max(z for _, z in data["silhouette"])
    ends = sorted((y for y, z in data["silhouette"] if z == crown_z), reverse=True)
    u = radians(start)
    for y in (ends[0], ends[-1]):
        wy = py + (y - py) * cos(u) + (crown_z - pz) * sin(u)
        wz = pz - (y - py) * sin(u) + (crown_z - pz) * cos(u)
        point = V(0, (wy - upper[1][1]) * 0.001, (wz - upper[1][2]) * 0.001)
        feet.append((top, j, point))

    trace = []
    contact = None
    peak = 0.0
    for i in range(round(0.56 / dt) + 1):
        t = i * dt
        base.EmptyAccumulator(k)
        top.EmptyAccumulator(j)
        phi = -degrees(base.GetRot().GetRotVec().x)
        total = start - degrees(top.GetRot().GetRotVec().x)
        w = top.GetAngVelParent().x - base.GetAngVelParent().x
        torque = -drag * max(-1, min(1, w / 0.05)) - 0.0015 * w
        top.AccumulateTorque(j, V(torque, 0, 0), False)
        base.AccumulateTorque(k, V(-torque, 0, 0), False)
        loads, gaps = [], []
        for owner, idx, point in feet:
            pos = owner.TransformPointLocalToParent(point)
            gap = pos.z - 0.001
            force = 0.0
            if gap <= 0:
                vel = owner.PointSpeedLocalToParent(point)
                force = max(0.0, -60000 * gap - 85 * vel.z)
                friction = -0.4 * force * max(-1, min(1, vel.y / 0.005))
                owner.AccumulateForce(idx, V(0, friction, force), pos, False)
            loads.append(force)
            gaps.append(gap * 1000)
        if contact is None and min(gaps[2:]) < 1e-7:
            contact = round(t, 6)
        peak = max(peak, gaps[0])
        if i % round(0.002 / dt) == 0:
            offset = base.GetPos()
            b = radians(phi)
            dy = offset.y * 1000 - lower[1][1] * cos(b) - lower[1][2] * sin(b)
            dz = offset.z * 1000 - lower[1][2] * cos(b) + lower[1][1] * sin(b)
            trace.append(
                [
                    round(t, 5),
                    round(total - phi, 4),
                    round(phi, 4),
                    round(dy, 4),
                    round(dz, 4),
                    *[round(f, 4) for f in loads],
                    *[round(g, 4) for g in gaps],
                ]
            )
        s.DoStepDynamics(dt)
    return {
        "trace": trace,
        "firstContact": contact,
        "frontPeak": round(peak, 4),
        "outcome": "both supported" if min(sum(loads[:2]), sum(loads[2:])) > 0 else "unsettled",
    }


def shake(case, level, slack_index, modulus=2580, dt=0.0001, friction=0.15):
    # Sliding coordinate in the accelerating cradle. The cam converts leaf
    # energy 1/2 k h(x)^2 to a force. Add dry drag in the sliding direction.
    mass = case["latch"][0] * 0.001
    s = system()
    b, k = body(s, case["latch"][0], [0, 0, 0], case["latch"][2])
    stiffness = leaf(modulus)
    h = np.asarray(DATA["cam"][slack_index])
    spring = np.gradient(0.5 * stiffness * h * h, 0.02)
    crest = int(np.argmax(h))
    x0 = -0.4 + 0.02 * crest
    trace = []
    peak = 0.0
    for i in range(round(1.0 / dt) + 1):
        t = dt * i
        x = b.GetPos().x * 1000
        v = b.GetPosDt().x
        peak = max(x, peak)
        # Six continuous cycles of horizontal acceleration, no impacts.
        a = G * level * sin(2 * pi * 6 * t)
        q = min(max(0, (x + 0.4) / 0.02), len(h) - 1.00001)
        n = int(q)
        pull = h[n] + (q - n) * (h[n + 1] - h[n])
        f = spring[n] + (q - n) * (spring[n + 1] - spring[n])
        force = mass * a - f - friction * (mass * G + stiffness * pull) * max(-1, min(1, v / 0.002))
        if x < -0.4:
            force += -40 * (x + 0.4) - min(0, v) * 14
        if i % round(0.002 / dt) == 0 or x >= x0:
            trace.append([round(t, 5), round(x, 5), round(pull, 5), round(a / G, 3)])
        if x >= x0:
            break
        b.EmptyAccumulator(k)
        b.AccumulateForce(k, V(float(force), 0, 0), b.GetPos(), False)
        s.DoStepDynamics(dt)
    return {
        "peak": round(peak, 4),
        "crest": round(x0, 4),
        "peakForce": round(float(max(spring)), 3),
        "crossed": bool(peak >= x0),
        "travel": round(float(max(h)), 4),
        "trace": trace,
    }


def rise(t):
    u = min(t / 0.10, 1.0)
    return u * u * (3 - 2 * u)


def corner(case, side, free=0.45, k=150.0, dt=0.00005):
    """Lower shell held level, vertical force 5 N near a front corner.
    Rigid cap with vertical, pitch and roll motion. Seating points can push
    but never pull. Pin and hook constraints act only after play is used up.
    """
    m, p, j = case["lid"]
    s = system(True)
    b, idx = body(s, m, [0, 0, 0], j)
    points = []
    for sx in (-1, 1):
        # Approximate the stadium rim with points on its straight and round sections.
        for deg in range(-90, 91, 15):
            points.append(
                (sx * (18 + 59.7 * cos(radians(deg))), 59.7 * sin(radians(deg)), 0.0, None)
            )
        points.append((sx * 37.9, 67.4, -0.3, 0.3))
    for x in [-24.6, -2.6]:
        points.append((x, -67, None, free))
    points = [((x - p[0]) * 0.001, (y - p[1]) * 0.001, lo, hi) for x, y, lo, hi in points]
    trace = []
    for i in range(round(0.20 / dt) + 1):
        t = i * dt
        v = b.GetPosDt().z
        w = b.GetAngVelParent()
        a = b.GetRot().GetRotVec()
        z = b.GetPos().z * 1000
        force = 5 * rise(t)
        f = force - 2 * v
        tx = (-45 - p[1]) * 0.001 * force - 0.002 * w.x
        ty = -(side * 55 - p[0]) * 0.001 * force - 0.002 * w.y
        for x, y, lo, hi in points:
            gap = z + 1000 * (a.x * y - a.y * x)
            if lo is not None and gap < lo:
                r = max(0, k * (lo - gap) - 32 * (v + w.x * y - w.y * x))
            elif hi is not None and gap > hi:
                r = min(0, k * (hi - gap) - 32 * (v + w.x * y - w.y * x))
            else:
                continue
            f += r
            tx += r * y
            ty -= r * x
        b.EmptyAccumulator(idx)
        b.AccumulateForce(idx, V(0, 0, float(f)), b.GetPos(), False)
        b.AccumulateTorque(idx, V(float(tx), float(ty), 0), False)
        if i % round(0.002 / dt) == 0:

            def height(x, y, z=z, a=a):
                return z + a.x * (y - p[1]) - a.y * (x - p[0])

            trace.append(
                [
                    round(t, 5),
                    round(z, 5),
                    round(a.x, 8),
                    round(a.y, 8),
                    round(height(-55, -45), 4),
                    round(height(55, -45), 4),
                    round(force, 4),
                ]
            )
        s.DoStepDynamics(dt)
    return {
        "trace": trace,
        "side": side,
        "clearance": free,
        "center": p.tolist(),
        "lift": trace[-1][4 if side == -1 else 5],
    }


def lead(separation):
    """Available radial relief for a rounded nose in a chamfered slot.
    Minimize wall-to-nose gap through the overlapping depths in section.
    """
    tip = 2.2 - separation
    if tip < 0:
        return None
    center = tip - 0.8
    d = min(0.3, max(0, center + 0.8 / sqrt(2)))
    return max(0, 0.3 - d) + 0.8 - sqrt(max(0, 0.8**2 - max(0, d - center) ** 2))


def planar(case, closing=True, nested=True, offset=0.45, k=130, dt=0.0001, loss=0):
    """Local planar contact springs at the ends of the four arc slots.
    The hinge prescribes pitch in closure. X, Y and yaw respond to contact.
    In the locked case apply a pure 0.10 N m couple, with the base fixed.
    """
    m, p, j = case["lid"]
    s = system()
    b, idx = body(s, m, [offset if closing else 0, 0, 0], j)
    # End cap centers projected to the seam. Use circular contacts on the
    # ends and the local normal for stations sliding along the arc.
    spots = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for end in (-1, 1):
                a = radians(71 + 6 * end)
                nx, ny = sx * cos(a), sy * sin(a)
                spots.append(
                    (sx * 18 + 57.7 * nx, 57.7 * ny, nx, ny, -end * sx * sin(a), end * sy * cos(a))
                )
    trace = []
    worst = 0.0
    for i in range(round((0.54 if closing else 0.24) / dt) + 1):
        t = i * dt
        alpha = radians(14 * (1 - rise(t * 0.2))) if closing else 0.0
        x, y = b.GetPos().x * 1000, b.GetPos().y * 1000
        yaw = b.GetRot().GetRotVec().z
        vx, vy = b.GetPosDt().x, b.GetPosDt().y
        wz = b.GetAngVelParent().z
        fx, fy = -8 * vx, -8 * vy
        tz = -0.04 * wz + (0 if closing else 0.10 * rise(t))
        total = 0.0
        # Bearing side faces and pin/bore clearance.
        for xx in [-37.9, 37.9]:
            for dx, dy, g in ((1, 0, 0.5), (0, 1, 0.30)):
                px = (x - yaw * (67.4 - p[1])) * dx + (y + yaw * (xx - p[0])) * dy
                if abs(px) <= g:
                    continue
                sign = 1 if px > 0 else -1
                arm = ((xx - p[0]) * dy - (67.4 - p[1]) * dx) * 0.001
                force = -sign * max(
                    0, k * (abs(px) - g) + sign * 38 * (vx * dx + vy * dy + wz * arm)
                )
                fx += force * dx
                fy += force * dy
                tz += force * arm
        if nested:
            for xx, yy, nx, ny, ex, ey in spots:
                distance = 67.4 - yy
                sep = distance * sin(alpha)
                allowance = lead(sep)
                if allowance is None:
                    continue
                ax, ay = xx - p[0], yy - p[1]
                # Hinge arc at the nearest interacting height. Rear
                # sockets are enlarged by 0.1 mm on the inward face.
                dx = x - yaw * ay
                dy = y + yaw * ax + distance * (1 - cos(alpha)) - (min(2.2, sep + 0.3)) * sin(alpha)
                extra = 0.05 if yy > 0 else 0.0
                normal = dx * nx + dy * ny + extra
                tang = max(0.0, dx * ex + dy * ey)
                r = hypot(normal, tang)
                pen = r - (0.20 + extra + allowance - loss)
                if pen <= 0:
                    continue
                ux, uy = (normal * nx + tang * ex) / r, (normal * ny + tang * ey) / r
                arm = (ax * uy - ay * ux) * 0.001
                reaction = max(0, k * pen + 30 * (vx * ux + vy * uy + arm * wz))
                total += reaction
                worst = max(worst, pen)
                fx -= ux * reaction
                fy -= uy * reaction
                tz -= arm * reaction
        if i % round(0.002 / dt) == 0:
            trace.append(
                [
                    round(t, 4),
                    round(x, 5),
                    round(y, 5),
                    round(degrees(yaw), 5),
                    round(degrees(alpha), 5),
                    round(total, 4),
                ]
            )
        b.EmptyAccumulator(idx)
        b.AccumulateForce(idx, V(float(fx), float(fy), 0), b.GetPos(), False)
        b.AccumulateTorque(idx, V(0, 0, float(tz)), False)
        s.DoStepDynamics(dt)
    return {
        "trace": trace,
        "penetration": round(worst, 5),
        "center": p.tolist(),
        "finalX": trace[-1][1],
        "yaw": trace[-1][3],
    }


def run():
    all_results = {}
    for profile in DATA["profiles"]:
        c = components(profile)
        result = all_results[profile] = {
            "printed": round(sum(x["g"] for x in DATA["profiles"][profile].values()), 1),
            "lid": round(c["lid"][0], 1),
            "mass": round(sum(m[0] for m in c.values()), 1),
            "angle": round(degrees(atan2(67.4 - c["lid"][1][1], c["lid"][1][2] - 68)), 2),
        }
        result["balance"] = [tipping(c, i) for i in range(3)]
        result["release"] = [[release(c, i, drag) for i in range(3)] for drag in [0.008, 0.04]]
        on_table = first_contact()
        result["supported"] = [
            [release(c, i, drag, start=on_table) for i in range(3)] for drag in [0.008, 0.04]
        ]
        print(profile, "table contact", on_table, flush=True)
        result["swing"] = [swing(c, angle, 0.008) for angle in (45, 108)]
        result["corner"] = [[corner(c, side, free) for side in (-1, 1)] for free in (0.45, 1.05)]
        result["twist"] = [planar(c, False, True, loss=loss) for loss in (0, 0.1)]
        # Control run isolates the added resistance of the interlocking rim.
        # Keep both bearings and the same load, with no lateral latch support.
        result["hingesOnly"] = planar(c, closing=False, nested=False)
        result["seat"] = [planar(c, offset=off) for off in (-0.45, 0, 0.45)]
        result["carry"] = [handle(c, n, profile) for n in range(3)]
        result["latch"] = [[shake(c, g, slack) for g in (1, 3, 5)] for slack in (0, 1, 2)]
        result["softLatch"] = shake(c, 5, 2, modulus=1600, friction=0.05)
        # Refine the most active time histories to distinguish timestep
        # artifacts from genuine changes. No claim of physical calibration.
        result["convergence"] = {}
        refined = release(c, 0, dt=0.00005)
        normal_run = result["release"][0][0]
        for key, normal, fine in [
            (
                "lid_contact_s",
                normal_run["firstContact"],
                refined["firstContact"],
            ),
            ("front_peak_mm", normal_run["frontPeak"], refined["frontPeak"]),
            ("final_tilt_deg", normal_run["trace"][-1][2], refined["trace"][-1][2]),
            ("right_mm", result["corner"][0][1]["lift"], corner(c, 1, dt=0.000025)["lift"]),
            ("yaw_deg", result["twist"][0]["yaw"], planar(c, False, dt=0.00005)["yaw"]),
            (
                "hinge_yaw_deg",
                result["hingesOnly"]["yaw"],
                planar(c, False, False, dt=0.00005)["yaw"],
            ),
            ("cam_mm", result["latch"][0][2]["peak"], shake(c, 5, 0, dt=0.00005)["peak"]),
            (
                "grip_mm",
                result["carry"][2]["deflection"],
                handle(c, 2, profile, steps=12)["deflection"],
            ),
        ]:
            result["convergence"][key] = [normal, fine]
        result["sensitivity"] = {}
        for k in (60, 300):
            result["sensitivity"][str(k)] = [
                corner(c, 1, k=k)["lift"],
                planar(c, False, k=k)["yaw"],
            ]
        assert result["balance"][0]["margin"][108] < 0 < result["balance"][2]["margin"][108]
        assert result["seat"][1]["penetration"] == 0 and all(
            r["penetration"] < 0.06 for r in result["seat"]
        )
        assert max(abs(x["finalX"]) for x in result["seat"]) < 0.20
        print(
            profile,
            result["angle"],
            result["mass"],
            result["convergence"],
            result["sensitivity"],
            flush=True,
        )
        for drag in result["release"]:
            print([(r["outcome"], r["trace"][-1][:3]) for r in drag])
        print("lifts", [[r["lift"] for r in arr] for arr in result["corner"]])
        print(
            "shake",
            [[r["peak"] for r in arr] for arr in result["latch"]],
            result["softLatch"]["peak"],
        )
        print("yaw", [r["yaw"] for r in result["twist"]], "gravity", result["swing"][1]["torque"])
    (HERE / "results.json").write_text(
        json.dumps(all_results, separators=(",", ":"), allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run()
