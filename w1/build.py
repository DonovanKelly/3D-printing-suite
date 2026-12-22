"""Generate the assembled W1 exterior in SolidCraft. All input lengths are mm."""
import argparse
import json
from math import pi, sin, cos
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
STEM = "Zomee-W1"
# All profiles are symmetric about X=0. Z=0 is the low edge of the shield.
# Stations are normalized (depth, full width, lower Z, upper Z, roundness).
# Use separate lofts so the tangent at the rolled shield cannot ripple through
# the housing. Width vs depth follows the orthographic W1 top product image.
PROFILE = [
    (0, 0), (.256, .010), (.485, .042), (.696, .105), (.86, .196),
    (.964, .301), (1, .428), (.991, .535), (.942, .65), (.865, .756),
    (.753, .851), (.608, .921), (.441, .968), (.228, .993), (0, 1),
]
# Longitudinal fit, revision 3. The two broadside views of IMG_7236 at
# 9.24 and 9.60 s put the cup closer to full depth for longer. Keep width,
# the control shoulder, rear shield, support, and depth datum unchanged.
SHELL = [
    (.155, .924, .032, .969, 0), (.235, .910, .033, .967, 0),
    (.335, .890, .035, .959, 0), (.430, .867, .037, .945, .01),
    (.530, .841, .040, .925, .035), (.625, .806, .047, .901, .08),
    (.730, .749, .074, .864, .16), (.820, .657, .115, .812, .27),
    (.905, .507, .169, .742, .44), (.966, .309, .235, .657, .68),
    (.985, .210, .274, .611, .8), (.996, .111, .323, .563, .9),
    (1, .049, .415, .535, .98),
]
# Extra stations keep the lip transition local in the V4 test model.
SHELL_V4 = [
    (.155, .924, .032, .969, 0), (.173, .921, .0322, .9689, 0),
    (.190, .918, .0324, .9686, 0), (.204, .9155, .0326, .9682, 0),
    (.219, .9129, .0328, .9677, 0), (.235, .910, .033, .967, 0),
    (.256, .906, .03345, .9659, 0), (.29, .8994, .0341, .9631, 0),
    *SHELL[2:],
]
SHIELD = [
    (.155, .953, .021, .979, 0), (.151, .975, .011, .989, 0),
    (.137, .991, .004, .996, 0), (.111, .998, .001, .999, 0),
    (.078, 1, 0, 1, 0), (.043, .997, .0015, .9985, 0),
    (.018, .989, .005, .995, 0), (.005, .971, .013, .987, 0),
    (0, .947, .024, .976, 0),
]
FUNNEL = [
    (-.012, .925, .034, .967, .01), (0, .880, .06, .944, .03),
    (.013, .713, .15, .865, .15), (.047, .511, .259, .763, .32),
    (.105, .355, .348, .677, .55), (.176, .242, .403, .625, .85),
    (.238, .198, .425, .603, 1), (.321, .191, .429, .599, 1),
    (.434, .191, .429, .599, 1), (.54, .191, .429, .599, 1),
]


# IMG_7238 and IMG_7239 show a longer roll at the collector end.
# In the center plane, the entries give the local low Z / RimHeight.
# Fade the correction out across the lower perimeter, leaving the rest alone.
ROLL = {
    "Shield": {.111: .0005, .137: .0015, .151: .0028, .155: .0035},
    "Shell": {.155: .0053, .173: .0093, .190: .0162, .204: .0250, .219: .0309},
}


def commands(width, height, depth, rise, revision=3):
    roll = ROLL if revision == 4 else {}
    steps = []
    sketches = []

    def add(command, **params):
        steps.append(dict(command=command, params=params))
        if command == "sketch.create":
            sketches.append(params["name"])

    for name, value in [("Width", width), ("RimHeight", height),
                        ("Depth", depth), ("TabRise", rise)]:
        add("parameters.add", name=name, expression=f"{value} mm")
    add("parameters.add", name="Height", expression="RimHeight + TabRise")

    def loft(label, stations, operation):
        sections = []
        for i, (d, span, bottom, top, blend) in enumerate(stations):
            name = f"{label}{i+1:02d}"
            add("sketch.create", name=name, plane="XZ", offset=f"-Depth*({d})")
            half = []
            for j, (x, z) in enumerate(PROFILE):
                a = pi*j/(len(PROFILE)-1)
                x = x*(1-blend) + sin(a)*blend
                z = z*(1-blend) + (1-cos(a))*0.5*blend
                edge = roll.get(label, {}).get(d, bottom)
                local_z = bottom + z*(top-bottom) + (edge-bottom)*(1-z)**12
                half.append((x*span*0.5*(0.99932 if label=="Shield" else 1), local_z))
            loop = half + [(-x, z) for x, z in half[-2:0:-1]]
            add("sketch.spline.fit_point", periodic=True,
                points=[[f"Width*{x:.7f}", f"-RimHeight*{z:.7f}"] for x, z in loop])
            sections.append(dict(sketch=name))
            add("sketch.finish")
        add("solid.loft", sections=sections, operation=operation, name=label,
            **({"body_name":"Pump"} if operation=="new" else {}))

    loft("Shell", SHELL_V4 if revision == 4 else SHELL, "new")
    loft("Shield", SHIELD, "join")
    loft("Funnel", FUNNEL, "cut")

    # IMG_7228 shows a curved, thin rib on the collector. A flat base and
    # rounded ends give it a shallow projection below the bowl, above Z=0.
    add("sketch.create", plane="XY", name="Footprint", offset="RimHeight*0.035")
    def arc(a, b, c):
        def pt(p):
            return [f"Width*{p[0]}", f"-Depth*{p[1]}"]
        add("sketch.arc.three_point", start=pt(a), through=pt(b), end=pt(c))
    arc((-.164, .601), (0, .718), (.164, .601))
    arc((.164, .601), (.163, .585), (.154, .585))
    arc((.154, .585), (0, .695), (-.154, .585))
    arc((-.154, .585), (-.163, .585), (-.164, .601))
    add("sketch.finish")
    add("solid.extrude", sketch="Footprint", distance="RimHeight*0.06",
        operation="join", name="Collector support")

    # The folded cover runs across the shoulder back to the plug.
    add("sketch.create", plane="XZ", offset="-Depth*0.119", name="TabSection")
    strap = [
        (-.212, "RimHeight*0.955"), (-.211, "RimHeight*0.976"),
        (-.205, "RimHeight*0.989"), (-.194, "RimHeight*0.999"),
        (-.179, "RimHeight+TabRise*0.37"), (-.16, "RimHeight+TabRise*0.61"),
        (-.135, "RimHeight+TabRise*0.74"), (-.105, "RimHeight+TabRise*0.73"),
        (-.064, "RimHeight+TabRise*0.60"), (.016, "RimHeight+TabRise*0.56"),
        (.016, "RimHeight+TabRise*0.09"), (-.064, "RimHeight+TabRise*0.13"),
        (-.105, "RimHeight+TabRise*0.25"), (-.135, "RimHeight+TabRise*0.26"),
        (-.16, "RimHeight+TabRise*0.13"), (-.178, "RimHeight*0.998"),
        (-.191, "RimHeight*0.991"), (-.198, "RimHeight*0.982"),
        (-.201, "RimHeight*0.972"), (-.201, "RimHeight*0.955"),
    ]
    add("sketch.line", points=[[f"Width*{x}", f"-({z})"] for x, z in strap],
        closed=True, infer=False)
    add("sketch.finish")
    add("solid.extrude", sketch="TabSection", distance="Depth*0.067",
        operation="join", name="Port cover tether")
    add("sketch.create", plane="XY", offset="RimHeight*0.988", name="Plug")
    add("sketch.rectangle.rounded", p0=["-Width*0.066", "-Depth*0.146"],
        p1=["Width*0.066", "-Depth*0.026"], radius="Depth*0.058")
    add("sketch.finish")
    add("solid.extrude", sketch="Plug", distance="RimHeight*0.012+TabRise",
        operation="join", name="Folded plug")

    def pick(x, d, z):
        return [round(width*x, 4), round(-depth*d, 4), round(height*z, 4)]

    # Split the projected shell at the stepped joint around the clear insert.
    side = pick(.44, .33, .49)
    add("sketch.create", plane="XZ", offset="-Depth*1.05", name="CollectorJoint")
    add("sketch.rectangle.rounded", p0=["-Width*0.219","-RimHeight*0.622"],
        p1=["Width*0.219","-RimHeight*0.50"], radius="Width*0.018")
    add("sketch.finish")
    add("solid.split_face", body="Pump", faces=[side],
        plane=dict(origin=[0, 0, "RimHeight*0.565"], normal=[0, 0, 1]))
    top_pick = pick(0, .49, .94)
    add("solid.split_face", body="Pump", faces=[top_pick], sketch="CollectorJoint", loops=True)
    add("appearance.assign", bodies=["Pump"], color="#D0EAE0")
    add("appearance.assign", body="Pump", faces=[pick(.42,.35,.30), pick(0,1,.513),
        pick(0,.986,.585), pick(0,.705,.035), pick(0,.718,.047), pick(0,.695,.047),
        pick(.164,.59,.048), pick(-.164,.59,.048)], color="#B7CBCD")
    add("appearance.assign", body="Pump", faces=[pick(0, .54, .515)], color="#557C79")

    add("sketch.create", plane="XY", offset="Height", name="ControlOutline")
    panel = [(0, .397), (.034, .374), (.061, .304), (.098, .259),
             (.145, .273), (.195, .335), (.224, .421), (.219, .527),
             (.186, .605), (.118, .663), (0, .692)]
    panel += [(-x, y) for x, y in panel[-2:0:-1]]
    add("sketch.spline.fit_point", periodic=True,
        points=[[f"Width*{x}", f"-Depth*{d}"] for x, d in panel])
    add("sketch.finish")
    add("solid.split_face", body="Pump", faces=[top_pick], sketch="ControlOutline", loops=True)
    add("sketch.create", plane="XY", offset="Height", name="PowerKey")
    add("sketch.circle.center", center=[0, "-Depth*0.30"], radius="Width*0.038")
    add("sketch.finish")
    add("solid.split_face", body="Pump", faces=[pick(0,.30,.962)], sketch="PowerKey", loops=True)
    add("sketch.create", plane="XY", offset="Height", name="KeyLayout")
    buttons = [(-.112, .36), (.112, .36), (-.161, .491), (.161, .491)]
    for x, d in buttons:
        add("sketch.circle.center", center=[f"Width*{x}", f"-Depth*{d}"], radius="Width*0.038")
    add("sketch.finish")
    add("solid.split_face", body="Pump", faces=[top_pick],
        sketch="KeyLayout", loops=True)
    add("appearance.assign", body="Pump", faces=[pick(0,.88,.765)], color="#A4D5C9")
    add("appearance.assign", body="Pump", faces=[top_pick], color="#202733")
    buttons.append((0, .30))
    add("appearance.assign", body="Pump", faces=[pick(x, d, .958-.29*x*x-.165*d*d) for x,d in buttons],
        color="#DEF2EB")
    add("browser.visibility", items=sketches, visible=False)
    return {"commands": steps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=float, default=112.8)
    parser.add_argument("--height", type=float, default=126.3, help="shield base to crown, excluding tether")
    parser.add_argument("--depth", type=float, default=70.0, help="estimated, rim plane to dome")
    parser.add_argument("--rise", type=float, default=2.3, help="folded tether above the rim")
    parser.add_argument("--revision", type=int, choices=[3, 4], default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output is None:
        args.output = HERE / "v4" if args.revision == 4 else HERE
    args.output.mkdir(parents=True, exist_ok=True)
    design = commands(args.width, args.height, args.depth, args.rise, args.revision)
    with tempfile.TemporaryDirectory(dir=args.output) as folder:
        dest = Path(folder) / STEM
        subprocess.run(["solidcraft-cli", "run", "-", "--param-check", "strict",
                        "--save", str(dest)+".sc", "--json-out", str(dest)+".json"],
                       text=True, input=json.dumps(design), check=True)
        report = json.loads(dest.with_suffix(".json").read_text())
        body, = report["bodies"]
        box = body["bbox"]
        dims = [hi-lo for lo, hi in zip(box["min"], box["max"])]
        print("X, Y, Z extents (mm)", [round(v, 3) for v in dims], flush=True)
        target = [args.width, args.depth, args.height+args.rise]
        if not body["closed"] or any(abs(a-b) > .15 for a, b in zip(dims, target)):
            raise ValueError(f"Unexpected envelope: {body}")
        subprocess.run(["solidcraft-cli", "run", "--in", str(dest)+".sc", "--quiet",
                        "--chord", "0.07", "--curved-faces", "chord", "--flat-faces", "compact",
                        "--out", str(dest)+".step", "--out", str(dest)+".3mf"], check=True)
        for suffix in [".sc", ".step", ".3mf"]:
            dest.with_suffix(suffix).replace(args.output / (STEM + suffix))


if __name__ == "__main__":
    main()
