"""Make a W1 Level case and three interchangeable front latches. Units are mm."""

import sys
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import level

NAME = "W1-Swing"
SEAM = level.SEAM
WALL = 61.5 - level.slim.INSET
AXIS = (0, -WALL - 5.8, SEAM + 11)
END = 20.4
FRONT = 10
BACK = 6.2
ARMS = {"Short": 1.8, "Paddle": 2.2, "Loop": 2.55}
PRIMARY = "Paddle"


def side(t, h):
    # t increases toward the user's hand. h is relative to the seam.
    return [-WALL - t, SEAM + h]


def face(x, h):
    # SolidCraft's XZ sketch uses the negative Z direction as its second axis.
    return [x, -SEAM - h]


def hinge(c):
    for label, sign in (("Left", -1), ("Right", 1)):
        start = -END if sign < 0 else 12.4
        c.draw(label + " pivot", "YZ", start)
        a = 5 / sqrt(2)
        p = side(5.8 + a, 11 + a)
        c.line(side(-1, 21.5), side(2.37, 21.5), p)
        c.arc(p, side(10.8, 11), side(5.8, 6))
        c.line(side(5.8, 6), side(-1, 6), side(-1, 21.5))
        c.add("sketch.circle.center", center=side(5.8, 11), radius="Axle/2")
        c.extrude(label + " latch mount", 8, "Lid")
        c.seat(
            label + " latch seat", "Lid", [sign * (END + 0.5), *AXIS[1:]], [-sign, 0, 0]
        )
        # Front access for the nut. Only the fixed knuckle is clamped.
        c.add(
            "solid.box",
            name=label + " latch nut",
            operation="cut",
            targets=["Lid"],
            corner=[-16.9 if sign < 0 else "16.9-NutSlot", -WALL - 12, AXIS[2] - 2.95],
            length="NutSlot",
            width=9.65,
            height="NutWidth",
        )


def keeper(c):
    # A stop sets the inward limit against the rigid crossbar, below both springs.
    c.draw("Press stop section", "YZ", -9)
    c.line(
        side(-0.8, -10),
        side(2.9, -10),
        side(5.9, -16.9),
        side(5.9, -19),
        side(-0.8, -25.7),
        closed=True,
    )
    c.extrude("Press stop", 18, "Cradle")

    # The two faces of the cam have different slopes. A rounded ridge
    # separates the shallow closing ramp from the shorter release ramp.
    def plan(x, t):
        return [x, -WALL - t]

    c.draw("Button outline", "XY", SEAM - 16.2)
    c.line(plan(-3.45, -1), plan(3.45, -1), plan(3.45, 10), plan(4.8, 11.1))
    c.arc(plan(4.8, 11.1), plan(5, 11.5), plan(4.76, 11.93))
    c.line(plan(4.76, 11.93), plan(3.12, 14.5), plan(-3.12, 14.5), plan(-4.76, 11.93))
    c.arc(plan(-4.76, 11.93), plan(-5, 11.5), plan(-4.8, 11.1))
    c.line(plan(-4.8, 11.1), plan(-3.45, 10), plan(-3.45, -1))
    c.extrude("Snap button", 4.7, "Cradle")
    # Relieve the underside for the rising arc of the crossbar on release.
    c.draw("Swing relief", "YZ", -6)
    c.line(side(7, -16.2), side(16, -14.46), side(16, -17), side(7, -17), closed=True)
    c.extrude("Button undercut", 12, "Cradle", "cut")


def window(c, width):
    # One continuous cut leaves two flexible fingers inside a rigid outer frame.
    inner, rail = 4.1, 9.25
    outer = inner + width
    r = (rail - outer) / 2
    c.draw("Twin spring slots", "XZ", -WALL - 11)
    for sign in (-1, 1):

        def p(x, h, sign=sign):
            return face(sign * x, h)

        c.line(p(inner, 4.8), p(inner, -14.55))
        c.arc(p(inner, -14.55), p(inner + 0.146447, -14.903553), p(inner + 0.5, -15.05))
        c.line(p(inner + 0.5, -15.05), p(outer - 0.5, -15.05))
        c.arc(p(outer - 0.5, -15.05), p(outer - 0.146447, -14.903553), p(outer, -14.55))
        c.line(p(outer, -14.55), p(outer, 5))
        c.arc(p(outer, 5), p(outer + r, 5 + r), p(rail, 5))
        c.line(p(rail, 5), p(rail, -15.6))
        c.arc(p(rail, -15.6), p(rail - 0.292893, -16.307107), p(rail - 1, -16.6))
        c.arc(p(inner, 4.8), p(inner - 0.351472, 5.648528), p(inner - 1.2, 6))
    for x, h in ((rail - 1, -16.6), (inner - 1.2, 6)):
        c.line(face(-x, h), face(x, h))
    c.extrude("Spring window", 11, "Latch", "cut")


def latch(c, variant):
    length, radius = {"Short": (23, 4), "Paddle": (29, 7), "Loop": (39, 9)}[variant]
    # A flat face keeps the full length of each spring against the plate.
    c.draw("Swing latch profile", "YZ", -12)
    c.line(side(FRONT, -length), side(FRONT, 12.7), side(8.77, 13.97))
    c.arc(side(8.77, 13.97), side(1.6, 11), side(5.8, 6.8))
    c.line(side(5.8, 6.8), side(BACK, 6.8), side(BACK, -length), side(FRONT, -length))
    c.add("sketch.circle.center", center=side(5.8, 11), radius="Axle/2")
    c.extrude(variant + " pull", 24, "Latch", "new")
    c.add(
        "solid.fillet",
        name="Tab corners",
        body="Latch",
        radius=radius,
        edges=[[x, *side(8, -length)] for x in (-12, 12)],
    )
    window(c, ARMS[variant])
    if variant == "Loop":
        c.draw("Finger opening", "XZ", -WALL - 11)
        c.add(
            "sketch.rectangle.rounded",
            p0=face(-8.9, -20.6),
            p1=face(8.9, -35.6),
            radius=6.5,
        )
        c.extrude("Finger loop", 6, "Latch", "cut")
    if variant == "Paddle":
        # The radiused hollow leaves a lip on the back for a fingertip.
        c.draw("Finger hollow", "YZ", -13)
        c.arc(side(BACK, -20), side(7.6, -23.5), side(BACK, -27))
        c.line(side(BACK, -27), side(4, -27), side(4, -20), side(BACK, -20))
        c.extrude("Pull lip", 26, "Latch", "cut")
        for i in range(3):
            h = -20.5 - 2.5 * i
            c.draw(f"Grip {i}", "XZ", -WALL - 11)
            span = 8 - i
            c.add(
                "sketch.rectangle.rounded",
                p0=face(-span, h + 0.65),
                p1=face(span, h - 0.65),
                radius=0.6,
            )
            c.extrude(f"Grip groove {i}", 1.5, "Latch", "cut")
    c.add(
        "solid.fillet",
        name="Finger edge",
        body="Latch",
        radius=0.8,
        edges=[[0, *side(BACK, -length)]],
    )


def build(variant):
    full = variant == PRIMARY
    if full:
        c = level.case()

        # Replace the rail features. Retain the Level rim and print datums.
        def index(name):
            return next(
                i for i, s in enumerate(c.steps) if s["params"].get("name") == name
            )

        del c.steps[index("Bottom track outline") : index("Captive slide tongue") + 1]
        i = next(
            i for i, s in enumerate(c.steps) if s["command"] == "appearance.assign"
        )
        faces = [
            s
            for s in c.steps[i:]
            if s["command"] == "body.print_face"
            and s["params"]["body"] in ("Lid", "Cradle", "Handle")
        ]
        c.steps = c.steps[:i]
        c.sketches = [
            s["params"]["name"] for s in c.steps if s["command"] == "sketch.create"
        ]
        hinge(c)
        keeper(c)
    else:
        c = level.slim.twin.design.Case()
    latch(c, variant)
    if full:
        c.add("appearance.assign", bodies=["Cradle", "Lid"], color="#F9F6EF")
        c.add("appearance.assign", bodies=["Handle", "Latch"], color="#318677")
        c.steps.extend(faces)
    c.add("body.print_face", body="Latch", point=[11, *side(FRONT, 0)])
    c.add("body.print_faces")
    c.add("browser.visibility", items=c.sketches, visible=False)
    if full:
        c.add("inspect.interference")
    return c


def export(folder, variant):
    c = build(variant)
    full = variant == PRIMARY
    result = c.run("--results")
    assert result[-3 if full else -2]["all_set"]
    if full:
        contacts = result[-1]
        print(contacts, flush=True)
        assert contacts["checked"] == 4 and contacts["count"] == 0
        assert not any(
            contacts[k] for k in ("truncated", "budget_exceeded", "unchecked")
        )
    for part in ["Cradle", "Lid", "Latch"] if full else ["Latch"]:
        file = variant if part == "Latch" else part
        c.add(
            "file.export",
            path=str(folder / (file + ".3mf")),
            bodies=[part],
            lay_on_print_faces=True,
            chord=0.02 if part == "Latch" else 0.03,
            curved_faces="chord",
            flat_faces="compact",
        )
    args = (
        [
            "--save",
            str(folder / (NAME + ".sc")),
            "--out",
            str(folder / (NAME + ".3mf")),
            "--chord",
            ".03",
            "--curved-faces",
            "chord",
            "--flat-faces",
            "compact",
        ]
        if full
        else []
    )
    title = NAME if full else variant
    result = c.run(*args, "--out", str(folder / (title + ".step")))
    assert len(result["bodies"]) == (4 if full else 1)
    for part in result["bodies"]:
        print(variant, part["name"], part["bbox"], flush=True)
        assert part["closed"]


if __name__ == "__main__":
    with TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp)
        for variant in ARMS:
            export(folder, variant)
        for file in folder.iterdir():
            file.replace(HERE / file.name)
