"""W1 twin-hinge revision, in millimeters. Uses the original case and 07 clamp."""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import design
from detent import build as spring

NAME = "W1-Twin-Hinge"
PIN_X = 50.3
# Height below the 138 mm datum, inner radius and half the straight run.
# Retain the apex over the controls. Flare out below the pivot and scoop.
CAVITY = [
    (3, 22.75, 1.5),
    (9, 28.3, 4.9),
    (12, 31, 10.6),
    (16, 38.5, 17.8),
    (21.5, 50.25, 18),
    (31, 55.9, 18),
    (46, 58.6, 18),
    (62, 59, 18),
]


class TwinCase(design.Case):
    def profile(self, name, z, dr, inner, span="Land"):
        if name.startswith("Lid inside "):
            depth, radius, half = CAVITY[int(name.split()[-1]) - 1]
            z, dr, span = f"Height-{depth}", 59 - radius, f"Land-{18 - half}"
        super().profile(name, z, dr, inner, span)

    def handle_access(self, label, side):
        # The lid prints upside down. Keep a 7.6 mm round driver clearance
        # and close the opening with two 45° tangents and a 1.6 mm bridge.
        radius, half_bridge = 3.8, 0.8
        tangent = radius / 2**0.5
        drop = 2 * tangent - half_bridge
        left = [8 - tangent, f"BailAxis-{tangent}"]
        right = [8 + tangent, f"BailAxis-{tangent}"]
        self.draw(label + " driver profile", "YZ", 54.25 if side > 0 else -79.25)
        self.arc(left, [8, f"BailAxis+{radius}"], right)
        self.line(
            right,
            [8 + half_bridge, f"BailAxis-{drop}"],
            [8 - half_bridge, f"BailAxis-{drop}"],
            left,
        )
        self.extrude(label + " driver access", 25, "Lid", "cut")

    def hinge(self):
        # The bearing closest to each screw head holds the nut. The inner
        # bearing supports the free tip so the lid lug sits in double shear.
        for side, sign in (("Left", -1), ("Right", 1)):
            for role, start, end, k, root in [
                ("inner", 28, 33.5, -1, 58),
                ("outer", 42.3, PIN_X, -1, 50.5),
                ("lid", 34, 41.8, 1, 55.5),
            ]:
                body = "Lid" if k > 0 else "Cradle"
                name = side + " " + role

                def p(y, h, k=k):
                    return [f"Rad+({y - 61.5})", f"Split+({k * h})"]

                self.draw(name + " profile", "YZ", start if sign > 0 else -end)
                a = p(root, 68.1 + 5 * 2**0.5 - root)
                b = p(68.1 + 5 / 2**0.5, 5 / 2**0.5)
                self.line(a, b)
                self.arc(b, p(68.1, -5), p(63.1, 0))
                self.line(p(63.1, 0), p(63.1, 0.75), p(root, 0.75), a)
                self.add("sketch.circle.center", center=p(68.1, 0), radius="Axle/2")
                self.extrude(name + " knuckle", end - start, body)
            self.seat(
                side + " pin seat",
                "Cradle",
                [sign * (PIN_X + 0.5), "Rad+6.6", "Split"],
                [-sign, 0, 0],
            )
            self.add(
                "solid.box",
                name=side + " hinge nut slot",
                operation="cut",
                targets=["Cradle"],
                corner=[-46.8 if sign < 0 else "46.8-NutSlot", "Rad+6.6-3.45", "Split-NutWidth/2"],
                length="NutSlot",
                width=10,
                height="NutWidth",
            )
        # Trim the webs to the curved pump bays before adding the dividers.
        for body, z, length in (("Cradle", 42, 26), ("Lid", 68, 20)):
            self.profile(body + " web trim", z, 0.35, True)
            self.add(
                "solid.extrude",
                name=body + " web relief",
                sketch=self.sketches[-1],
                distance=length,
                operation="cut",
                targets=[body],
            )

    def latch(self):
        super().latch()
        # As on 07, cut the alignment key through the spring foot as well.
        i = next(
            i for i, s in enumerate(self.steps) if s["params"].get("name") == "Alignment groove"
        )
        tail = self.steps[i:]
        self.steps = self.steps[:i]
        spring.detent(self)
        self.steps.extend(tail)
        # Cut the central race from the solid part of the lower rail. Its
        # floor stops the slide dropping when the upper hook has no rail.
        self.add(
            "solid.box",
            name="Continuous keeper groove",
            operation="cut",
            targets=["Cradle"],
            corner=[-25, "-Rad-7.8", "Split-4.45"],
            length=50,
            width=3.5,
            height=2.6,
        )
        self.add(
            "solid.box",
            name="Captive slide tongue",
            operation="join",
            targets=["Slide"],
            corner=[-24.6, "-Rad-7.7", "Split-3.85"],
            length=22,
            width=2.9,
            height=1.4,
        )


def case(variant=TwinCase):
    c = variant()
    c.shell(False)
    c.shell(True)
    c.hinge()
    c.locate()
    # Leave the crown flat against the bed, retaining just the internal guide.
    c.upper_guide()
    c.handle()
    c.latch()
    c.complete()
    for step in c.steps:
        if step["command"] == "body.print_face" and step["params"]["body"] == "Clamp":
            step["params"]["point"] = [-19, -66, spring.FLOOR]
    return c


def export(c, directory, name):
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        folder = Path(tmp)
        model = folder / name
        results = c.run("--results")
        contacts = results[-1]
        print(contacts, flush=True)
        assert results[-3]["all_set"]
        assert contacts["checked"] == 5 and contacts["count"] == 0
        assert not any(contacts[k] for k in ("truncated", "budget_exceeded", "unchecked"))
        for part in ("Cradle", "Lid", "Slide"):
            c.add(
                "file.export",
                path=str(folder / (part + ".3mf")),
                bodies=[part],
                lay_on_print_faces=True,
                chord=0.03,
                curved_faces="chord",
                flat_faces="compact",
            )
        result = c.run(
            "--save",
            str(model) + ".sc",
            "--out",
            str(model) + ".step",
            "--out",
            str(model) + ".3mf",
            "--chord",
            ".03",
            "--curved-faces",
            "chord",
            "--flat-faces",
            "compact",
        )
        assert len(result["bodies"]) == 5
        for part in result["bodies"]:
            print(part["name"], part["bbox"], flush=True)
            assert part["closed"]
        for path in folder.iterdir():
            path.replace(directory / path.name)


def main():
    export(case(), HERE, NAME)


if __name__ == "__main__":
    main()
