"""Printable copy stand. Millimetres, Y up, +Z toward the reader."""

from dataclasses import dataclass
from math import cos, radians, sin, sqrt
from pathlib import Path

import manifold3d as md
import trimesh

INCH = 25.4
STOPS = range(12, 22)
DEFAULT = 17
VERSIONS = ("Shelf", "Pack", "Fold")
POST_Z = -260
UPPER = -18
GAP = 0.32
FOOT_X = 310
AXIS = {"x": (0, 90, 0), "y": (-90, 0, 0), "z": (0, 0, 0)}
COLORS = {
    "rail": "99acb5",
    "joint": "17595d",
    "light": "288481",
    "grip": "f88027",
    "splice": "308985",
    "steel": "c8d4d5",
    "screen": "0c1d28",
    "body": "283b48",
    "lens": "142038",
}


def box(size, center):
    return md.Manifold.cube(size, center=True).translate(center)


def round_box(width, height, depth, radius, center, axis="y"):
    """Extrude a rounded rectangle along one axis."""
    u, v, length = {
        "x": (depth, height, width),
        "y": (width, depth, height),
        "z": (width, height, depth),
    }[axis]
    section = md.CrossSection.square((u - 2 * radius, v - 2 * radius), center=True)
    section = section.offset(radius, quality=28)
    return (
        section.extrude(length)
        .translate((0, 0, -length / 2))
        .rotate(AXIS[axis])
        .translate(center)
    )


def rod(axis, center, diameter, length, sides=32):
    return (
        md.Manifold.cylinder(length, diameter / 2, quality=sides, center=True)
        .rotate(AXIS[axis])
        .translate(center)
    )


@dataclass
class Part:
    name: str
    color: str
    solid: md.Manifold
    group: str = "base"
    up: str = "y"


@dataclass
class Joint:
    """Measure grip along the screw, from its countersink to the nut seat."""

    name: str
    first: str
    second: str
    seat: tuple
    direction: str
    diameter: int
    length: int
    grip: float

    def place(self, solid):
        rotation = {"y": (-90, 0, 0), "-y": (90, 0, 0), "-x": (0, -90, 0)}[
            self.direction
        ]
        return solid.rotate(rotation).translate(self.seat)

    def cuts(self):
        d = self.diameter
        r = d + 0.8
        # A straight recess gives tool access above a 90 degree flat head.
        bore = rod("z", (0, 0, 10), d + 0.6, 60)
        recess = rod("z", (0, 0, -12), 2 * r, 24)
        cone = md.Manifold.cylinder(r, r, 0, quality=32)
        return self.place(bore + recess + cone), self.place(bore)

    def well(self):
        across = self.diameter + 3.45
        return self.place(rod("z", (0, 0, self.grip + 12), 2 * across / sqrt(3), 24, 6))

    def hardware(self):
        d = self.diameter
        offset = 0.65
        shank = rod("z", (0, 0, offset + self.length / 2), d, self.length)
        head = md.Manifold.cylinder(d / 2, d, d / 2, quality=32).translate(
            (0, 0, offset + 0.1)
        )
        head += rod("z", (0, 0, offset + 0.05), 2 * d, 0.1)
        key = rod("z", (0, 0, offset), (3 if d == 5 else 2.5) * 2 / sqrt(3), 3.2, 6)
        screw = (head + shank) - key
        t = {4: 3.2, 5: 4.0}[d]
        nut = rod("z", (0, 0, self.grip + t / 2), (d + 3) * 2 / sqrt(3), t, 6)
        nut -= rod("z", (0, 0, self.grip + t / 2), d + 0.1, t + 2)
        return self.place(screw), self.place(nut)


class Stand:
    def __init__(self):
        self.parts = {}
        self.joints = []

    def part(self, name, solid, color="rail", up="y", group="base"):
        self.parts[name] = Part(name, color, solid, group, up)

    def fasten(
        self, first, second, seat, direction, diameter, length, grip, *, pocket=True
    ):
        joint = Joint(
            f"{first} {len(self.joints) + 1}",
            first,
            second,
            seat,
            direction,
            diameter,
            length,
            grip,
        )
        self.joints.append(joint)
        a, b = self.parts[first], self.parts[second]
        c1, c2 = joint.cuts()
        a.solid -= c1
        b.solid -= c2
        if pocket:
            b.solid -= joint.well()
        screw, nut = joint.hardware()
        self.part(joint.name + " screw", screw, "steel", "", a.group)
        self.part(joint.name + " nut", nut, "steel", "", a.group)

    def printed(self):
        return {k: v for k, v in self.parts.items() if v.up}


def foot_key(x, extra=0):
    # Slide the wider end into the wing from above. Both parts rest on the table.
    a = 7.5 + extra * 1.1
    points = [
        (-a + 1.2, 3),
        (a - 1.2, 3),
        (a + 6 + 0.4 * extra, -15 - extra),
        (-a - 6 - 0.4 * extra, -15 - extra),
    ]
    return (
        md.CrossSection.hull_points(points)
        .extrude(46 + 2 * extra)
        .rotate((90, 0, 0))
        .translate((x, 46 + extra, -224))
    )


def socket(extra=0):
    return box((20 + 2 * extra, 90, 72 + 2 * extra), (60, 57, POST_Z))


def rail_key(sign, extra=0):
    # A second pair of drop-in joints shortens the backpack crossbar.
    a = 7.5 + 1.1 * extra
    edge = 116 * sign
    profile = [
        (sign * u, v)
        for u, v in [
            (3, -a + 1.2),
            (3, a - 1.2),
            (-15 - extra, a + 6 + 0.4 * extra),
            (-15 - extra, -a - 6 - 0.4 * extra),
        ]
    ]
    return (
        md.CrossSection.hull_points(profile)
        .extrude(40 + 2 * extra)
        .rotate((90, 0, 0))
        .translate((edge, 40 + extra, POST_Z))
    )


def hinge_slot(j, y, z):
    """Sweep the lock screw and its recessed head through a quarter circle."""
    r = j.diameter + 0.8
    tools = [
        rod("z", (0, 0, 10), j.diameter + 0.6, 60),
        rod("z", (0, 0, -12), 2 * r, 24),
        md.Manifold.cylinder(r, r, 0, quality=32),
    ]
    dy, dz = j.seat[1] - y, j.seat[2] - z
    cuts = []
    for tool in tools:
        start = j.place(tool)
        previous = start
        for a in range(5, 91, 5):
            t = radians(a)
            current = start.translate(
                (0, dy * (cos(t) - 1) - dz * sin(t), dz * (cos(t) - 1) + dy * sin(t))
            )
            cuts.append(md.Manifold.batch_hull([previous, current]))
            previous = current
    return md.Manifold.batch_boolean(cuts, md.OpType.Add)


def folding_heel(x):
    # Chamfer the back so the foot clears the table as it swings up.
    outline = [
        (-267, 18),
        (-267, 53),
        (-205, 53),
        (-186, 12),
        (-173, 12),
        (-173, 0),
        (-249, 0),
    ]
    block = (
        md.CrossSection(outline[::-1])
        .extrude(20)
        .rotate((0, -90, 0))
        .translate((x + 10, 0, 0))
    )
    extension = round_box(40, 12, 150, 5, (x, 6, -117))
    return (block + extension) - round_box(16, 16, 59, 7, (x, 6, -122))


def deck(s, version):
    pack, fold = version == "Pack", version == "Fold"
    z = POST_Z
    middle = box((232 if pack else 220, 12, 88), (0, 6, z))
    if pack:
        for sign in [-1, 1]:
            middle += box((30, 40, 44), (101 * sign, 20, z))
            middle -= rail_key(sign, GAP)
    # Leave solid walls all around the post. Three ribs brace the left wall.
    middle += box((35, 82, 88), (60, 52, z))
    for dz in (0, -40, 40):
        tri = md.CrossSection([[(-13, 11), (44, 11), (44, 91)]])
        middle += tri.extrude(6).translate((0, 0, z + dz - 3))
    middle -= socket(GAP)
    middle -= round_box(43, 16, 49, 9, (-46, 6, z))
    s.part("Hub", middle, "joint")
    for side, sign in [("Left", -1), ("Right", 1)]:
        x = sign * FOOT_X
        rear = box(
            (214 if pack else 220, 12, 72), ((223 if pack else 220) * sign, 6, z)
        )
        if pack:
            rear += box((28, 40, 44), (130 * sign, 20, z))
            rear += rail_key(sign)
        if fold:
            rear -= box((32, 16, 68), (x + 6, 6, -255))
            rear += box((10, 54, 64), (x - 15, 27, -256))
        else:
            rear += box((40, 35, 29), (x, 28.5, -238.5))
            rear -= foot_key(x, GAP)
        rear -= round_box(96, 16, 43, 10, (209 * sign, 6, z))
        s.part(side + " wing", rear)
        for name, zc in [("heel", -125), ("toe", 65 if fold else 73)]:
            runner = round_box(40, 12, 214 if fold else 198, 5, (x, 6, zc))
            runner -= round_box(16, 16, 85, 7, (x, 6, zc))
            if name == "heel":
                if fold:
                    runner = folding_heel(x)
                else:
                    runner += box((40, 46, 31), (x, 23, -208.5))
                    runner += foot_key(x)
            s.part(side + " " + name, runner, up="y" if name == "heel" else "-y")
        if fold:
            for height in (18, 41):
                s.fasten(
                    side + " heel",
                    side + " wing",
                    (x - 1, height, -249),
                    "-x",
                    4,
                    20,
                    15,
                )
            s.parts[side + " heel"].solid -= hinge_slot(s.joints[-1], 18, -249)
        # The shorter screws sit 4 mm deeper in the foot joint.
        for kind, first, second, xc, zc, w, d in [
            ("link", "Hub", side + " wing", sign * 110, z, 62, 68),
            ("join", side + " heel", side + " toe", x, -42 if fold else -26, 38, 96),
        ]:
            if pack and kind == "link":
                continue
            name = side + " " + kind
            s.part(name, round_box(w, 7, d, 5, (xc, 15.5, zc)), "joint")
            for a, part in [(-1, first), (1, second)]:
                for b in (-1, 1):
                    if kind == "link":
                        px, pz = xc + sign * a * 18, zc + b * 21
                    else:
                        px, pz = xc + b * 9, zc + a * (25 + 11 * b)
                    inset = 4 if kind == "join" else 0
                    s.fasten(
                        part, name, (px, inset, pz), "y", 4, 20 - inset, 15 - inset
                    )


def mast(s, version):
    z = POST_Z
    pack = version == "Pack"
    ends = (12, 150, 375.7, 534) if pack else (12, 200, 401.1, 534)
    names = ("Lower", "Middle", "Upper")
    for name, lo, hi in zip(names, ends, ends[1:]):
        s.part(name, box((20, hi - lo, 72), (60, (lo + hi) / 2, z)), up="x")
    if pack:
        lower = s.parts["Lower"]
        lower.solid += box((34, 105, 86), (60, 157.5, z))
        lower.solid -= box((20 + 2 * GAP, 72, 72 + 2 * GAP), (60, 186, z))
        lower.up = "-y"
    if version == "Fold":
        for dz in (-20, 20):
            s.fasten("Hub", "Lower", (77.5, 55, z + dz), "-x", 5, 20, 14.5)
            s.parts["Hub"].solid -= s.joints[-1].well()
    for i, y in enumerate(ends[1:-1]):
        if pack and i == 0:
            continue
        splice = f"Splice {i + 1}"
        plate = round_box(8.5, 98, 72, 6, (45.75, y, z), "x")
        plate -= round_box(12, 87, 18, 6, (45.75, y, z), "x")
        s.part(splice, plate, "splice", "-x")
        for a, part in [(-1, names[i]), (1, names[i + 1])]:
            for dz in (-22, 22):
                s.fasten(part, splice, (61, y + a * 29, z + dz), "-x", 5, 20, 14.5)
    for n in range(min(STOPS) - 2, max(STOPS) + 1):
        y = n * INCH + UPPER
        post = "Upper" if y > ends[2] else "Middle"
        drill = Joint("height", "", "", (79, y, z), "-x", 5, 20, 14.5)
        s.parts[post].solid -= drill.cuts()[1] + drill.well()


def shoe(clearance=0):
    # The groove opens below the arm. Its closed end rests on top of the shoe.
    a = 10 + clearance * 1.42
    corners = [
        (70, -8, POST_Z - a),
        (70, -8, POST_Z + a),
        (79, -8, POST_Z - a - 9),
        (79, -8, POST_Z + a + 9),
    ]
    if clearance:
        corners = [
            (
                x + (clearance if x == 79 else -clearance),
                y,
                z + (1 if z > POST_Z else -1) * (clearance if x == 79 else -clearance),
            )
            for x, y, z in corners
        ]
    low = -94 if clearance else -80
    return md.Manifold.hull_points(corners + [(x, low, z) for x, y, z in corners])


def arm(s, version):
    fold = version == "Fold"
    # A single side-printed triangular web reaches the tongue of the tray.
    back = -296 if fold else -285
    outline = [(back, -2), (back, -91), (-234, -91), (-110, -38), (-54, -38), (-54, -2)]

    def web(points):
        face = md.CrossSection.hull_points(points)
        return face.extrude(20).rotate((0, -90, 0)).translate((90, 0, 0))

    beam = web(outline)
    for points in [
        [(-232, -15), (-232, -75), (-188, -15)],
        [(-217, -72), (-174, -17), (-127, -34)],
    ]:
        cut = md.CrossSection.hull_points(points).offset(-4).offset(4, quality=20)
        beam -= cut.extrude(24).rotate((0, -90, 0)).translate((92, 0, 0))
    if fold:
        s.part("Boom", beam, "joint", "x", "lift")
    else:
        s.part("Boom", beam - shoe(GAP), "joint", "-x", "lift")
        s.part("Shoe", shoe(), "grip", "-x", "lift")
    mount = "Boom" if fold else "Shoe"
    for dy in (UPPER, UPPER - (1 if fold else 2) * INCH):
        # The mast has the same bore and nut seat at every height.
        j = Joint(
            f"Height {len(s.joints) + 1}",
            mount,
            "post",
            (79, dy, POST_Z),
            "-x",
            5,
            20,
            14.5,
        )
        s.parts[mount].solid -= j.cuts()[0]
        if fold and dy != UPPER:
            s.parts[mount].solid -= hinge_slot(j, UPPER, POST_Z)
        s.joints.append(j)
        screw, nut = j.hardware()
        s.part(j.name + " screw", screw, "steel", "", "lift")
        s.part(j.name + " nut", nut, "steel", "", "lift")


def slot(x1, z1, x2, z2, y, d, h):
    ends = [rod("y", (x, y, z), d, h) for x, z in [(x1, z1), (x2, z2)]]
    return md.Manifold.batch_hull(ends)


def cradle(s, length=162, width=82):
    # The reference phone starts at x=-21, z=-22. Its back sits at y=5.
    tray = round_box(216, 7, 156, 9, (78, 1.5, 34))
    tray += round_box(76, 7, 101, 8, (80, 1.5, -58))
    tray -= round_box(57, 12, 93, 1.5, (11.5, 2, 27.5))
    tray += round_box(6, 15, 103, 2.5, (-24.5, 11, 26))
    tray += round_box(205, 15, 5, 2, (78, 11, -25))
    # Two piers keep the bridge clear of the screen and the sliding fence.
    for dz in (-34, 103):
        tray += round_box(18, 21, 17, 4, (66, 14.5, dz))
    for x in (49, 86):
        tray -= slot(x, 42, x, 85, 1.5, 4.7, 12)
    for z in (-5, 16):
        tray -= slot(103, z, 176, z, 1.5, 4.7, 12)
    s.part("Tray", tray, "light", "y", "lift")
    for dz in (-94, -66):
        s.fasten("Tray", "Boom", (80, 5, dz), "-y", 4, 16, 11.3, pocket=False)
        # Feed the nut in sideways. Its flats stop it from turning.
        channel = box((16, 3.8, 7.55), (83, -8.2, dz))
        s.parts["Boom"].solid -= channel

    bridge = round_box(14, 5, 152, 5, (66, 27.5, 34.5))
    s.part("Keeper", bridge, "grip", "y", "lift")
    for dz in (-34, 103):
        s.fasten("Keeper", "Tray", (66, 30, dz), "-y", 4, 16, 11.5)
    # The keeper pivots at the back. Its open slot slips under the front head.
    lip = s.joints[-1].place(md.Manifold.cylinder(5.1, 5.1, 0, quality=32))
    s.parts["Keeper"].solid -= md.Manifold.batch_hull([lip, lip.translate((-10, 0, 0))])
    s.parts["Keeper"].solid -= slot(56, 103, 66, 103, 28, 5.2, 10)
    for name, along, front in [
        ("End", True, length - 20.5),
        ("Side", False, width - 21.5),
    ]:
        if along:
            stop = round_box(19, 5, 40, 3, (front + 9.5, 7.5, 5.5))
            stop += round_box(5, 14, 40, 2, (front + 2.5, 12, 5.5))
            points = [(front + 11, z) for z in (-5, 16)]
        else:
            stop = round_box(62, 5, 19, 3, (65.5, 7.5, front + 9.5))
            stop += round_box(62, 14, 5, 2, (65.5, 12, front + 2.5))
            points = [(x, front + 11) for x in (49, 86)]
        s.part(name, stop, "grip", "y", "lift")
        for px, pz in points:
            s.fasten(name, "Tray", (px, 10, pz), "-y", 4, 16, 12, pocket=False)


def phone():
    yield Part("case", "body", round_box(162, 11, 82, 12, (60, 10.5, 19)), "phone")
    yield Part("display", "screen", round_box(156, 1, 76, 10, (60, 16.5, 19)), "phone")
    yield Part("camera island", "body", round_box(42, 3, 42, 9, (5, 3.5, 4)), "phone")
    for i, (dx, dz) in enumerate([(0, 0), (16, -9), (10, 16)]):
        yield Part(f"lens rim {i}", "steel", rod("y", (dx, 1.1, dz), 15, 1.8), "phone")
        yield Part(f"glass {i}", "lens", rod("y", (dx, 0.1, dz), 13, 0.2), "phone")


def design(version):
    assert version in VERSIONS
    s = Stand()
    deck(s, version)
    mast(s, version)
    arm(s, version)
    cradle(s)
    for part in phone():
        part.up = ""
        s.parts[part.name] = part
    return s


def geometry(part):
    data = part.solid.to_mesh()
    mesh = trimesh.Trimesh(data.vert_properties[:, :3], data.tri_verts, process=False)
    if not mesh.is_volume or mesh.body_count != 1:
        raise ValueError(part.name)
    return mesh


def export(parts, filename):
    scene = trimesh.Scene()
    for part in parts:
        mesh = geometry(part)
        if part.group != "base":
            mesh.apply_translation([0, DEFAULT * INCH, 0])
        mesh.apply_scale(0.001)
        color = bytes.fromhex(COLORS[part.color] + "ff")
        material = trimesh.visual.material.PBRMaterial(
            name=part.color,
            baseColorFactor=list(color),
            roughnessFactor=0.55,
            metallicFactor=0.35 if part.color in ("rail", "steel") else 0.04,
        )
        mesh.visual = trimesh.visual.TextureVisuals(material=material)
        scene.add_geometry(
            mesh,
            node_name=part.group + "_" + part.name.replace(" ", "_"),
            geom_name=part.name,
        )

    def linear_colors(tree):
        for material in tree["materials"]:
            color = material["pbrMetallicRoughness"]["baseColorFactor"]
            color[:3] = [
                ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
                for c in color[:3]
            ]

    data = trimesh.exchange.gltf.export_glb(
        scene, include_normals=False, tree_postprocessor=linear_colors
    )
    Path(__file__).with_name(filename).write_bytes(data)


if __name__ == "__main__":
    for version in VERSIONS:
        export(design(version).parts.values(), version + ".glb")
