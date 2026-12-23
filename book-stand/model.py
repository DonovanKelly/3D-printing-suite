"""Adjustable copy stand concept. Millimetres, Y up, +Z toward the reader."""

from dataclasses import dataclass
from pathlib import Path

import manifold3d as md
import trimesh

INCH = 25.4
STOPS = range(12, 22)
DEFAULT = 17
POST_X, POST_Z = 82, -260
PIN_Y = -48
FOOT_X = 312
AXIS = {"x": (0, 90, 0), "y": (-90, 0, 0), "z": (0, 0, 0)}
COLORS = {
    "rail": "99acb5",
    "joint": "17595d",
    "light": "288481",
    "grip": "f88027",
    "rubber": "203238",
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


def tube(axis, center, length):
    outside, inside = [25] * 3, [21] * 3
    i = "xyz".index(axis)
    outside[i], inside[i] = length, length + 2
    return round_box(*outside, 1.6, center, axis) - round_box(
        *inside, 0.5, center, axis
    )


@dataclass
class Part:
    name: str
    color: str
    solid: md.Manifold
    group: str = "base"


def bolt(name, axis, center, span, group="base"):
    """M5 fastener envelope. Span is the thickness between the head and nut."""

    def at(offset):
        pos = list(center)
        pos["xyz".index(axis)] += offset
        return pos

    shank = rod(axis, at(-3), 5, span + 6)
    head = rod(axis, at(2 + span / 2), 9, 4) - rod(axis, at(4 + span / 2), 4.7, 4, 6)
    nut = rod(axis, at(-2.2 - span / 2), 9.2, 4.4, 6)
    return Part(name, "steel", shank + head + nut, group)


def base():
    rail = tube("x", (0, 21, POST_Z), 2 * (FOOT_X - 27))
    for sign, side in [(-1, "left"), (1, "right")]:
        x = sign * FOOT_X
        leg = tube("z", (x, 21, POST_Z + 222), 400)
        corner = round_box(96, 38, 44, 10, (x - sign * 26, 21, POST_Z))
        corner += round_box(44, 38, 96, 10, (x, 21, POST_Z + 26))
        corner -= box((52, 25.6, 25.6), (x - sign * 52, 21, POST_Z))
        corner -= box((25.6, 25.6, 56), (x, 21, POST_Z + 49))
        for dx, z in [(x - sign * 51, POST_Z), (x, POST_Z + 50)]:
            hole = rod("y", (dx, 21, z), 5.6, 50)
            rail -= hole
            leg -= hole
            corner -= hole
            corner -= rod("y", (dx, 4, z), 11.5, 8)
            yield bolt(
                side + (" rail screw" if z == POST_Z else " leg screw"),
                "y",
                (dx, 24, z),
                32,
            )
        yield Part(side + " elbow", "joint", corner)
        yield Part(side + " runner", "rail", leg)
        shoe = round_box(44, 38, 55, 11, (x, 21, POST_Z + 400))
        shoe -= box((25.6, 25.6, 52), (x, 21, POST_Z + 397))
        yield Part(side + " shoe", "light", shoe)
        for end, z in [("back", POST_Z), ("front", POST_Z + 400)]:
            yield Part(
                side + " " + end + " pad", "rubber", round_box(37, 2, 38, 9, (x, 1, z))
            )

    x, z = POST_X, POST_Z
    socket = round_box(104, 38, 65, 12, (x, 21, z))
    socket += round_box(50, 96, 50, 8, (x, 59, z))
    socket -= box((110, 25.6, 25.6), (x, 21, z))
    socket -= box((25.6, 74, 25.6), (x, 75, z))
    for dx in [-35, 35]:
        hole = rod("z", (x + dx, 21, z), 5.6, 82)
        rail -= hole
        socket -= hole
        yield bolt(f"post base {dx}", "z", (x + dx, 21, z), 65)
    mast = tube("y", (x, 338, z), 600)
    for y in [56, 89]:
        hole = rod("x", (x, y, z), 5.6, 60)
        mast -= hole
        socket -= hole
        yield bolt(f"post screw {y}", "x", (x, y, z), 50)
    for stop in STOPS:
        mast -= rod("x", (x, stop * INCH + PIN_Y, z), 6.5, 36)
    yield Part("rear rail", "rail", rail)
    yield Part("post socket", "joint", socket)
    yield Part("post", "rail", mast)
    yield Part("top cap", "light", round_box(32, 7, 32, 5, (x, 641.5, z)))


def lift():
    x, z = POST_X, POST_Z
    collar = round_box(48, 96, 48, 7, (x, -21, z))
    collar += round_box(42, 42, 80, 6, (x, -17, z + 58), "z")
    web = md.CrossSection([[(z + 21, -66), (z + 92, -35), (z + 21, -35)]])
    collar += (
        web.extrude(12).translate((0, 0, -6)).rotate((0, -90, 0)).translate((x, 0, 0))
    )
    collar -= box((25.8, 100, 25.8), (x, -21, z))
    collar -= rod("x", (x, PIN_Y, z), 6.5, 56)
    collar -= box((25.6, 25.6, 87), (x, -17, z + 59.5))
    beam = tube("z", (x, -17, -94), 300)
    for dz in (38, 78):
        center = (x, -17, z + dz)
        hole = rod("x", center, 5.6, 54)
        collar -= hole
        beam -= hole
        yield bolt(f"arm screw {dz}", "x", center, 42, "lift")
    # The thumb screw takes up side play. The through pin carries the arm.
    collar -= rod("x", (x + 19, 13, z), 6.5, 16)
    collar -= box((5.6, 22, 10.6), (x + 18.5, 18.8, z))
    adjuster_nut = box((5, 10, 10), (x + 18.5, 13, z))
    adjuster_nut -= rod("x", (x + 18.5, 13, z), 6.2, 7)
    yield Part("adjuster nut", "steel", adjuster_nut, "lift")
    yield Part("sliding collar", "joint", collar, "lift")
    yield Part("adjuster shaft", "steel", rod("x", (x + 22.5, 13, z), 6, 20), "lift")
    knob = rod("x", (x + 38, 13, z), 30, 12, 12)
    knob += rod("x", (x + 29, 13, z), 14, 6)
    yield Part(
        "play adjuster", "grip", knob - rod("x", (x + 29, 13, z), 6.3, 10), "lift"
    )
    pin = rod("x", (x + 3, PIN_Y, z), 6, 54)
    pin += rod("x", (x - 26, PIN_Y, z), 12, 4)
    pin += md.Manifold.sphere(1.6, 20).translate((x + 27, PIN_Y + 2.6, z))
    yield Part("height pin", "steel", pin, "lift")
    yield Part("pin handle", "grip", rod("x", (x - 37, PIN_Y, z), 23, 18, 12), "lift")

    # The lens centre is the origin of the moving assembly.
    saddle = round_box(41, 41, 94, 6, (x, -17, 14), "z")
    saddle -= box((25.6, 25.6, 92), (x, -17, 11))
    for dz in (-14, 38):
        center = (x, -17, dz)
        hole = rod("x", center, 5.6, 52)
        saddle -= hole
        beam -= hole
        yield bolt(f"saddle screw {dz}", "x", center, 41, "lift")
    yield Part("arm", "rail", beam, "lift")
    tray = round_box(115, 6, 99, 9, (92.5, 0, 19))
    # Catch the far corner of the case without boxing in the camera island.
    tray += round_box(76, 6, 30, 9, (11, 0, 53.5))
    tray += round_box(6, 13, 13, 2, (-25, 7.5, 47.5))
    tray += round_box(58, 13, 5, 2, (14, 7.5, 63))
    for dz in (-25, 63):
        tray += round_box(110, 13, 5, 2, (92, 7.5, dz))
    for dz in (-10, 48):
        tray += round_box(6, 15, 23, 2, (145, 8.5, dz))
    yield Part("open cradle", "light", tray + saddle, "lift")
    for dx in (51, 129):
        yield Part(
            f"liner {dx}", "rubber", round_box(13, 2, 74, 4, (dx, 4, 19)), "lift"
        )
    band = round_box(12, 26, 106, 5, (114, 7, 19), "x")
    band -= round_box(16, 20, 102, 1, (114, 7, 19), "x")
    yield Part("retaining band", "grip", band, "lift")


def phone():
    yield Part("case", "body", round_box(162, 11, 82, 12, (60, 10.5, 19)), "phone")
    yield Part("display", "screen", round_box(156, 1, 76, 10, (60, 16.5, 19)), "phone")
    yield Part("camera island", "body", round_box(46, 3, 46, 9, (5, 3.5, 3)), "phone")
    for i, (dx, dz) in enumerate([(0, 0), (16, -9), (10, 16)]):
        yield Part(f"lens rim {i}", "steel", rod("y", (dx, 1.1, dz), 15, 1.8), "phone")
        yield Part(f"glass {i}", "lens", rod("y", (dx, 0.1, dz), 13, 0.2), "phone")


def assembly():
    return [*base(), *lift(), *phone()]


def geometry(part):
    data = part.solid.to_mesh()
    mesh = trimesh.Trimesh(data.vert_properties[:, :3], data.tri_verts, process=False)
    if not mesh.is_volume or mesh.body_count != 1:
        raise ValueError(part.name)
    return mesh


def export(parts):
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
    Path(__file__).with_name("stand.glb").write_bytes(data)


if __name__ == "__main__":
    export(assembly())
