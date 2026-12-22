"""Parametric W1 clamshell. Run with SolidCraft CLI 0.68.0 on PATH, in mm."""

import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "W1-Case"
# Coordinates here describe the shells standing on the print bed. The open
# ends are at the split. Radius changes are offsets from the equator.
BASE = [(0, 20), (10, 12), (20, 5.9), (31, 2), (41, 0.25), (47, 0)]
# Heights below the nominal 138 mm datum and offsets from the waist.
# The inner loft follows the W1 shoulder envelope with the covers down.
CAP = [(-4.5, 14), (2, 10), (13, 6.2), (25, 3.2), (37, 1.05), (48, 0)]
WELLS = [(3, 36.25), (9, 30.8), (15, 24.25), (21, 18.35), (29, 12.5), (40, 7.15), (52, 2.85), (62, 0)]
# Half-length of the straight center of each inside stadium. The high
# sections taper in both directions to follow the two sloping housings.
SPANS = (1.5, 4.9, 8.9, 12.1, 15.5, 17.55, 18, 18)


class Case:
    def __init__(self):
        self.steps = []
        self.sketches = []
        for key, expr in [
            ("PumpWidth", "112.8 mm"),
            ("PumpDepth", "70 mm"),
            ("PumpHeight", "128.6 mm"),
            ("SidePlay", "2.6 mm"),
            ("DomePlay", "3.7 mm"),
            ("HalfGap", "3.3 mm"),
            ("Wall", "2.5 mm"),
            ("Floor", "3 mm"),
            ("RoofPlay", "3.4 mm"),
            ("Rad", "PumpWidth/2+SidePlay+Wall"),
            ("Land", "PumpDepth+HalfGap+DomePlay+Wall-Rad"),
            ("Height", "PumpHeight+2*Floor+RoofPlay"),
            ("Split", "68 mm"),
            ("Axle", "3.6 mm"),
            ("HeadSeat", "7 mm"),
            ("NutWidth", "5.9 mm"),
            ("NutSlot", "2.85 mm"),
            ("Crown", "Height+4.5"),
            ("BailAxis", "Crown-5.7"),
            ("FootLift", "3.9 mm"),
        ]:
            self.add("parameters.add", name=key, expression=expr)

    def add(self, command, **params):
        self.steps.append({"command": command, "params": params})
        if command == "sketch.create":
            self.sketches.append(params["name"])

    def draw(self, name, plane, offset):
        self.add("sketch.create", name=name, plane=plane, offset=offset)

    def line(self, *points, closed=False):
        self.add("sketch.line", points=points, closed=closed, infer=False)

    def arc(self, a, m, b):
        self.add("sketch.arc.three_point", start=a, through=m, end=b)

    def finish(self):
        self.add("sketch.finish")

    def extrude(self, name, distance, target, operation="join"):
        self.finish()
        scope = {"body_name": target} if operation == "new" else {"targets": [target]}
        self.add(
            "solid.extrude",
            name=name,
            distance=distance,
            operation=operation,
            sketch=self.sketches[-1],
            **scope,
        )

    def profile(self, name, z, dr, inner, span="Land"):
        self.draw(name, "XY", z)
        r = f"Rad-{dr:g}" + ("-Wall" if inner else "")
        left = f"-({span})"
        bottom = f"-({r})"
        a, b, c, d = ([span, r], [left, r], [left, bottom], [span, bottom])
        self.line(a, b)
        self.arc(b, [f"{left}-({r})", 0], c)
        self.line(c, d)
        self.arc(d, [f"{span}+({r})", 0], a)
        self.finish()

    def shell(self, lid):
        body = "Lid" if lid else "Cradle"
        band = "Height-Split" if lid else "Split"
        rows = CAP if lid else BASE
        # Cut away the inside of the loft. At the steepest part of the
        # shoulder allow extra radial stock to maintain normal thickness.
        for inner in (False, True):
            if lid and inner:
                rows = WELLS
            curve = []
            prefix = body + (" inside" if inner else " outside")
            for i, (level, dr) in enumerate(rows):
                sketch = f"{prefix} {i + 1}"
                if inner and not lid:
                    if i == 0:
                        level = "Floor"
                        dr -= 1.65
                    else:
                        dr += (0.64, 0.42, 0.18, 0.04, 0)[i - 1]
                offset = f"Height-({level})" if lid else level
                self.profile(
                    sketch, offset, dr, inner, f"Land-{18 - SPANS[i]}" if lid and inner else "Land"
                )
                curve.append({"sketch": sketch})
            scope = {"targets": [body]} if inner else {"body_name": body}
            shoulder = {
                "command": "solid.loft",
                "params": dict(
                    sections=curve,
                    operation="cut" if inner else "new",
                    name=prefix + " shoulder",
                    **scope,
                ),
            }
            belt = {
                "command": "solid.extrude",
                "params": {
                    "name": prefix + " belt",
                    "sketch": sketch,
                    "direction": "negative" if lid else "positive",
                    "distance": f"{band}-{rows[-1][0]}" + ("+1" if inner else ""),
                    "operation": "cut" if inner else "join",
                    "targets": [body],
                },
            }
            self.steps.extend([belt, shoulder] if inner else [shoulder, belt])
        self.add("solid.chamfer", name=body + " seam", body=body, edges=[[79.5, 0, 68]], distance=0.42)

    def locate(self):
        # Two small shelves lie just below the collector feet. The low
        # guide separates the inner faces as the cups drop straight in.
        for side, sign in [("Left", "-"), ("Right", "")]:
            center = sign + "(HalfGap+PumpDepth*0.645)"
            self.draw(side + " pad outline", "XY", "Floor-.6")
            self.add(
                "sketch.rectangle.rounded", p0=[center + "-7", -20], p1=[center + "+7", 20], radius=6
            )
            self.extrude(side + " foot rest", "FootLift+.6", "Cradle")
            self.add(
                "solid.fillet",
                body="Cradle",
                name=side + " pad round",
                radius=1.2,
                edges=[[(-1 if sign else 1) * 48.45 + 7, 0, 6.9]],
            )
        self.draw("Separator profile", "YZ", -1.6)
        self.line([-32, "Floor-.5"], [32, "Floor-.5"], [32, "Floor+12"])
        self.arc([32, "Floor+12"], [28.48528, "Floor+20.48528"], [20, "Floor+24"])
        self.line([20, "Floor+24"], [-20, "Floor+24"])
        self.arc([-20, "Floor+24"], [-28.48528, "Floor+20.48528"], [-32, "Floor+12"])
        self.line([-32, "Floor+12"], [-32, "Floor-.5"])
        self.extrude("Flange separator", 3.2, "Cradle")
        self.add(
            "solid.fillet",
            body="Cradle",
            name="Soften guide",
            radius=1.3,
            edges=[[-1.6, 0, 27], [1.6, 0, 27]],
        )

    def seat(self, name, target, start, axis):
        # The tool starts 0.5 mm outside the face. A 90 degree cone leaves
        # a HeadSeat opening and terminates inside the clearance bore.
        self.add(
            "solid.cone",
            name=name,
            operation="cut",
            targets=[target],
            base=start,
            axis=axis,
            diameter="HeadSeat+1",
            top_diameter=2.6,
            height="(HeadSeat+1-2.6)/2",
        )

    def hinge(self):
        # Each M3 x 16 screw clamps only the fixed outer knuckle. Its free
        # end runs in the centre barrel with 0.55 mm between moving faces.
        for label, x, span, k in [
            ("Left", -17.5, 8, -1),
            ("Right", 9.5, 8, -1),
            ("Centre", -8.95, 17.9, 1),
        ]:

            def p(d, h, k=k):
                return [f"Rad+({d})", f"Split+({k * h})"]

            body = "Cradle" if k < 0 else "Lid"
            self.draw(label + " ear profile", "YZ", x)
            self.line(p(-0.7, 18.066666667), p(10.6, 3))
            self.arc(p(10.6, 3), p(6.6, -5), p(1.6, 0))
            self.line(p(1.6, 0), p(1.6, 0.75), p(-0.7, 0.75), p(-0.7, 18.066666667))
            self.add("sketch.circle.center", center=p(6.6, 0), radius="Axle/2")
            self.extrude(label + " knuckle", span, body)

        for label, sign in [("Left", -1), ("Right", 1)]:
            self.seat(
                label + " hinge countersink", "Cradle", [sign * 18, "Rad+6.6", "Split"], [-sign, 0, 0]
            )
            # Feed the nuts in from the rear, with a flat at top and bottom.
            self.add(
                "solid.box",
                name=label + " hinge nut slot",
                operation="cut",
                targets=["Cradle"],
                corner=[-14 if sign < 0 else "14-NutSlot", "Rad+6.6-3.45", "Split-NutWidth/2"],
                length="NutSlot",
                width=10,
                height="NutWidth",
            )

    def upper_guide(self):
        # A rounded central web guides the two silicone rims without
        # bearing on the folded covers. It drops into their 6.6 mm gap.
        self.draw("Upper guide profile", "YZ", -1.55)
        self.line([-22, "Height-.5"], [-22, "Height-20"])
        self.arc([-22, "Height-20"], [-16.727922061, "Height-32.727922061"], [-4, "Height-38"])
        self.line([-4, "Height-38"], [4, "Height-38"])
        self.arc([4, "Height-38"], [16.727922061, "Height-32.727922061"], [22, "Height-20"])
        self.line([22, "Height-20"], [22, "Height-.5"], [-22, "Height-.5"])
        self.extrude("Upper flange separator", 3.1, "Lid")

        self.add(
            "solid.fillet",
            name="Guide edge rounds",
            body="Lid",
            radius=1.1,
            edges=[[-1.55, 0, 100], [1.55, 0, 100]],
        )

    def contour(self):
        self.upper_guide()
        # Lower the roof between the two crowns. The groove opens onto
        # the crossbar recess to give the fingers a second purchase.
        def v(x, down):
            return [x, f"-Crown+({down})"]

        self.draw("Crown valley", "XZ", -30)
        self.line(v(-17, -2), v(-17, 0))
        self.arc(v(-17, 0), v(-11.88, 0.88), v(-7.5, 3.15))
        self.arc(v(-7.5, 3.15), v(0, 5), v(7.5, 3.15))
        self.arc(v(7.5, 3.15), v(11.88, 0.88), v(17, 0))
        self.line(v(17, 0), v(17, -2), v(-17, -2))
        self.extrude("Twin crowns", 88, "Lid", "cut")

    def handle_access(self, label, side):
        self.add(
            "solid.cylinder",
            name=label + " Access",
            operation="cut",
            targets=["Lid"],
            base=[side * 54.25, 8, "BailAxis"],
            axis=[side, 0, 0],
            diameter=7.6,
            height=25,
        )

    def handle(self):
        # The same rounded U outline defines the handle and its recess.
        # The central opening is open at the pivot end.
        def outline(g, back, tip):
            half = 46 + g
            lead = -39 - g
            inner = 37 - g
            rail = -28.4 + g
            rad = 6.8 + g
            r = 3.8 - g
            s = 0.70710678118
            self.line([-39.2, lead], [39.2, lead])
            self.arc([39.2, lead], [39.2 + rad * s, -32.2 - rad * s], [half, -32.2])
            self.line([half, -32.2], [half, back])
            if tip:
                self.arc([half, back], [half - tip + tip * s, back + tip * s], [half - tip, back + tip])
                self.line([half - tip, back + tip], [inner + tip, back + tip])
                self.arc(
                    [inner + tip, back + tip], [inner + tip - tip * s, back + tip * s], [inner, back]
                )
            else:
                self.line([half, back], [inner, back])
            self.line([inner, back], [inner, -24.6])
            self.arc([inner, -24.6], [33.2 + r * s, -24.6 - r * s], [33.2, rail])
            self.line([33.2, rail], [-33.2, rail])
            self.arc([-33.2, rail], [-33.2 - r * s, -24.6 - r * s], [-inner, -24.6])
            self.line([-inner, -24.6], [-inner, back])
            if tip:
                self.arc(
                    [-inner, back], [-inner - tip + tip * s, back + tip * s], [-inner - tip, back + tip]
                )
                self.line([-inner - tip, back + tip], [-half + tip, back + tip])
                self.arc(
                    [-half + tip, back + tip], [-half + tip - tip * s, back + tip * s], [-half, back]
                )
            else:
                self.line([-inner, back], [-half, back])
            self.line([-half, back], [-half, -32.2])
            self.arc([-half, -32.2], [-39.2 - rad * s, -32.2 - rad * s], [-39.2, lead])

        self.draw("Handle pocket outline", "XY", "Crown-8.3")
        outline(0.85, 12, 2.3)
        self.extrude("Recessed grip seat", 10, "Lid", "cut")
        self.add(
            "solid.cylinder",
            name="Finger scoop",
            operation="cut",
            targets=["Lid"],
            base=[0, -61, "Crown+2"],
            axis="Y",
            radius=17,
            height=26.85,
        )

        for s, label in [(-1, "Left"), (1, "Right")]:
            # The inner journal and the outer nut wall both support the
            # screw. The bolt clamps only the outside wall.
            self.add(
                "solid.cylinder",
                name=label + " Pivot",
                operation="cut",
                targets=["Lid"],
                base=[s * 33.1, 8, "BailAxis"],
                axis=[s, 0, 0],
                diameter="Axle",
                height=33,
            )
            self.handle_access(label, s)
            self.seat(label + " recessed head", "Lid", [54.75 * s, 8, "BailAxis"], [-s, 0, 0])
            self.add(
                "solid.box",
                name=label + " inside nut feed",
                operation="cut",
                targets=["Lid"],
                corner=[48.15 if s == 1 else "-48.15-NutSlot", "8-NutWidth/2", "BailAxis-30"],
                length="NutSlot",
                width="NutWidth",
                height=33.45,
            )
            self.draw(label + " boss relief", "XY", "BailAxis-5.8")
            self.add(
                "sketch.rectangle.rounded",
                p0=[s * 41.5 - 5.35, -0.3],
                p1=[s * 41.5 + 5.35, 14.3],
                radius=2.3,
            )
            self.extrude(label + " boss clearance", 6, "Lid", "cut")

        # Flat upper face for printing. Same offset arms and curved grip
        # as the Medbox, with a 92 mm span and a 74 mm hand opening.
        self.draw("Compact folding bail", "XY", "Crown-7.6")
        outline(0, 8, 0)
        self.extrude("Grip and arms", 6.9, "Handle", "new")
        for s, label in [(-1, "Left"), (1, "Right")]:

            def p(y, d):
                return [y, f"BailAxis+({d})"]

            self.draw(label + " pivot section", "YZ", -46 if s < 0 else 37)
            self.line(p(1, -1.9), p(2.829, -1.9), p(4.464466, -3.535534))
            self.arc(p(4.464466, -3.535534), p(13, 0), p(8, 5))
            self.line(p(8, 5), p(1, 5), p(1, -1.9))
            self.extrude(label + " bearing eye", 9, "Handle")
            self.add(
                "solid.cylinder",
                name=label + " eye bore",
                operation="cut",
                targets=["Handle"],
                base=[36 * s, 8, "BailAxis"],
                axis=[s, 0, 0],
                diameter="Axle",
                height=11,
            )
        self.add(
            "solid.fillet",
            name="Comfort grip",
            body="Handle",
            radius=2,
            edges=[[0, -39, 134.9], [0, -28.4, 134.9]],
        )

    def latch(self):
        # Box With Sliding Latch.3mf has a 50 mm track with one half of
        # the upper rail on the lid. Its other half parks on the cradle.
        # Coordinates are outward distance from the front and height from
        # the seam. The locked center is 0.4 mm from its left end stop.
        def p(t, h):
            return [f"-Rad-({t})", f"Split+({h})"]

        def profile(name, part, x, w, points, op="join"):
            self.draw(name + " outline", "YZ", x)
            self.line(*(p(*a) for a in points), closed=True)
            self.extrude(name, w, part, op)

        # Continuous lower track. Leave the back open beneath it so the
        # small clamp can be fitted from below, with the nuts in place.
        profile(
            "Bottom track",
            "Cradle",
            -25,
            50,
            [
                (-1.45, -0.65),
                (7, -0.65),
                (7, -9.25),
                (5.4, -9.25),
                (5.4, -5.65),
                (1.35, -5.65),
                (1.35, -18.5),
                (-1.45, -22),
            ],
        )
        profile("Parking rail", "Cradle", 0.4, 24.6, [(5.4, -1), (7, -1), (7, 9.25), (5.4, 9.25)])
        # Full-height shoulders stop the slider before it runs off.
        for x in (-28.5, 25):
            profile(
                f"Slide stop {x}",
                "Cradle",
                x,
                3.5,
                [
                    (-1.45, -0.65),
                    (9.6, -0.65),
                    (10.6, -1.65),
                    (10.6, -18.5),
                    (-2.4, -33.5),
                    (-2.4, -18.5),
                    (-1.45, -18.5),
                ],
            )
        # Keep the unlocked half clear of the lid as the lid swings up.
        profile(
            "Top track backing",
            "Lid",
            -25,
            50,
            [(-1.45, 0.65), (3.05, 0.65), (3.05, 11), (-1.45, 16.5)],
        )
        profile(
            "Locking rail",
            "Lid",
            -25,
            24.6,
            [(2.6, 0.65), (7, 0.65), (7, 9.25), (5.4, 9.25), (5.4, 5.65), (2.6, 5.65)],
        )
        # Source main slider has a 22 x 32 mm body and a 3.2 mm return.
        # A matched key and slot keep the rear clamp square to the front.
        profile(
            "Slider",
            "Slide",
            -24.6,
            22,
            [
                (11.1, -17.5),
                (11.1, 14.5),
                (3.5, 14.5),
                (3.5, 6.5),
                (4.5, 6.5),
                (5, 7),
                (5, 9.7),
                (7.3, 9.7),
                (7.3, -17.5),
            ],
            "new",
        )
        self.add(
            "solid.box",
            name="Clamp key",
            operation="join",
            targets=["Slide"],
            corner=[-14.35, "-Rad-7.6", "Split-17.5"],
            length=1.5,
            width=1.25,
            height=7.7,
        )
        for i in range(-2, 3):
            x = -13.6 + i * 4.03
            self.draw(f"Grip rib {i} outline", "XY", "Split-9.35")
            self.line(
                [x - 1.75, "-Rad-10.95"],
                [x - 0.5, "-Rad-12.2"],
                [x + 0.5, "-Rad-12.2"],
                [x + 1.75, "-Rad-10.95"],
                closed=True,
            )
            self.extrude(f"Grip rib {i}", 21.35, "Slide")
        # The thicker lower half provides two recessed nut seats to use
        # the kit's shortest M3 screws instead of threading into plastic.
        profile(
            "Latch clamp",
            "Clamp",
            -24.6,
            22,
            [
                (7.3, -17.5),
                (7.3, -9.7),
                (5, -9.7),
                (5, -7),
                (4.5, -6.5),
                (3.5, -6.5),
                (3.5, -9.7),
                (2.25, -9.7),
                (2.25, -17.5),
            ],
            "new",
        )
        self.add(
            "solid.box",
            name="Alignment groove",
            operation="cut",
            targets=["Clamp"],
            corner=[-14.65, "-Rad-8", "Split-18"],
            length=2.1,
            width=2,
            height=8.6,
        )
        for x in (-19.7, -7.5):
            for part in ("Slide", "Clamp"):
                self.add(
                    "solid.cylinder",
                    name=part + f" bore {x}",
                    operation="cut",
                    targets=[part],
                    base=[x, "-Rad-12", "Split-13.55"],
                    axis="Y",
                    diameter="Axle",
                    height=11,
                )
            self.seat(f"Slide seat {x}", "Slide", [x, "-Rad-11.6", "Split-13.55"], [0, 1, 0])
            self.draw(f"Slide nut {x} profile", "XZ", "-Rad-5.6")
            self.line(
                *[
                    [x + dx, f"-Split+13.55+({dz})"]
                    for dx, dz in [
                        (-3.40637, 0),
                        (-1.70318, 2.95),
                        (1.70318, 2.95),
                        (3.40637, 0),
                        (1.70318, -2.95),
                        (-1.70318, -2.95),
                    ]
                ],
                closed=True,
            )
            self.extrude(f"Clamp nut {x}", 4, "Clamp", "cut")

    def complete(self):
        self.add(
            "appearance.assign",
            bodies=["Cradle", "Lid", "Handle", "Slide", "Clamp"],
            color="#F9F6EF",
        )
        for part, p in [
            ("Cradle", [0, 0, 0]),
            ("Slide", [-24.6, -70.5, 68]),
            ("Clamp", [-24.6, -66, 54]),
            ("Lid", [28, 0, 142.5]),
            ("Handle", [0, -34, 141.8]),
        ]:
            self.add("body.print_face", body=part, point=p)
        self.add("body.print_faces")
        self.add("browser.visibility", items=self.sketches, visible=False)
        self.add("inspect.interference")

    def run(self, *args):
        proc = subprocess.run(
            ["solidcraft-cli", "run", "-", "--param-check", "strict", *args],
            input=json.dumps({"commands": self.steps}),
            text=True,
            stdout=subprocess.PIPE,
            check=False,
        )
        if proc.returncode:
            raise RuntimeError(proc.stdout[-1300:])
        return json.loads(proc.stdout)


def build():
    c = Case()
    c.shell(False)
    c.shell(True)
    c.locate()
    c.hinge()
    c.contour()
    c.handle()
    c.latch()
    c.complete()
    return c


def main():
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        dest = Path(tmp) / NAME
        c = build()
        # Check all contacts in the closed assembly before export.
        result = c.run("--results")
        assert result[-3]["all_set"]
        contacts = result[-1]
        assert contacts["checked"] == 5 and contacts["count"] == 0
        assert not any(contacts[k] for k in ("truncated", "budget_exceeded", "unchecked"))
        for part in ("Cradle", "Lid", "Handle", "Slide", "Clamp"):
            c.add(
                "file.export",
                path=str(Path(tmp) / f"{part}.3mf"),
                bodies=[part],
                lay_on_print_faces=True,
                chord=0.03,
                curved_faces="chord",
                flat_faces="compact",
            )
        data = c.run(
            "--save",
            str(dest) + ".sc",
            "--out",
            str(dest) + ".step",
            "--out",
            str(dest) + ".3mf",
            "--chord",
            ".03",
            "--curved-faces",
            "chord",
            "--flat-faces",
            "compact",
        )
        expected = {
            "Slide": (22, 8.7, 32),
            "Clamp": (22, 5.05, 11),
            "Cradle": (159, 145.2, 77.25),
            "Lid": (159, 141.6, 79.5),
            "Handle": (92, 52, 10),
        }
        assert len(data["bodies"]) == 5
        for b in data["bodies"]:
            box = b["bbox"]
            dims = [hi - lo for hi, lo in zip(box["max"], box["min"])]
            print(b["name"], [round(d, 3) for d in dims], flush=True)
            assert b["closed"] and max(abs(d - e) for d, e in zip(dims, expected[b["name"]])) < 0.05
        (HERE / "parts").mkdir(exist_ok=True)
        for part in expected:
            (Path(tmp) / f"{part}.3mf").replace(HERE / "parts" / f"{part}.3mf")
        for suffix in [".sc", ".step", ".3mf"]:
            dest.with_suffix(suffix).replace(HERE / (NAME + suffix))


if __name__ == "__main__":
    main()
