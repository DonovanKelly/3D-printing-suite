"""Lay the printed members flat on P1S plates. All coordinates are in mm."""

import argparse
import json
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import trimesh as tm

from model import INCH, POST_Z, UPPER, VERSIONS, Part, box, design, geometry

HERE = Path(__file__).resolve().parent
LAYOUTS = {
    "00-Fit": [
        ("M5 head", 74, 110),
        ("M5 nut", 74, 145),
        ("M4 side head", 128, 110),
        ("M4 side nut", 128, 145),
        ("M4 base head", 168, 110),
        ("M4 base nut", 168, 145),
        ("Arm groove", 74, 188),
        ("Foot key", 128, 188),
        ("Wing slot", 178, 188),
        ("Post end", 48, 53),
        ("Post socket", 144, 53, 90),
    ],
    "01-Tray": [("Tray", 133, 128), ("Side", 58, 206), ("End", 200, 207)],
    "02-Arm": [
        ("Boom", 128, 77),
        ("Splice 1", 45, 177),
        ("Splice 2", 124, 177),
        ("Left link", 206, 177),
        ("Keeper", 92, 240, 90),
    ],
    "03-Post": [
        ("Lower", 50, 128),
        ("Middle", 128, 128),
        ("Upper", 206, 95),
        ("Right link", 206, 205),
    ],
    "04-Base": [("Left wing", 133, 41), ("Hub", 133, 128), ("Right wing", 133, 215)],
    "05-Feet": [
        ("Left heel", 133, 50, 90),
        ("Right heel", 133, 95, 90),
        ("Left toe", 106, 140, 90),
        ("Right toe", 106, 185, 90),
        ("Shoe", 230, 163),
        ("Left join", 57, 230, 90),
        ("Right join", 159, 230, 90),
    ],
}


def layouts(version):
    result = LAYOUTS.copy()
    if version == "Pack":
        result["02-Arm"] = [
            ("Boom", 128, 77),
            ("Splice 2", 128, 176),
            ("Keeper", 92, 240, 90),
        ]
        result["03-Post"] = [
            ("Lower", 53, 128, 90),
            ("Middle", 138, 128),
            ("Upper", 215, 128),
        ]
        result["04-Base"] = [
            ("Left wing", 135, 41),
            ("Hub", 128, 128),
            ("Right wing", 135, 215),
        ]
    if version == "Fold":
        result["05-Feet"] = [
            (n, 128 if "join" not in n else x, y, *a)
            for n, x, y, *a in LAYOUTS["05-Feet"]
            if n != "Shoe"
        ]
    return result


def with_samples(parts):
    # Cut test pieces from the joints. Keep the same build face.
    result = parts.copy()
    # The shared sample plate uses the shelf joints. The pack uses the same
    # sliding profiles. On the folding stand only the screw samples apply.
    if "Shoe" not in parts or "Right link" not in parts:
        parts = design("Shelf").printed()
    for name, source, center, extent in [
        ("M5 head", "Shoe", (74, UPPER, POST_Z), (12, 20, 42)),
        ("Arm groove", "Boom", (80, -54, POST_Z), (22, 16, 50)),
        ("Foot key", "Right heel", (310, 5, -227), (41, 10, 28)),
        ("Wing slot", "Right wing", (310, 5, -234), (40, 10, 21)),
        ("Post end", "Lower", (60, 18, POST_Z), (22, 12, 74)),
        ("Post socket", "Hub", (60, 23, POST_Z), (35, 12, 88)),
        ("M5 nut", "Upper", (60, 21 * INCH + UPPER, POST_Z), (22, 22, 22)),
        ("M4 side head", "Tray", (80, 1.5, -94), (20, 9, 20)),
        ("M4 side nut", "Boom", (80, -12, -94), (22, 20, 20)),
        ("M4 base head", "Right wing", (128, 6, -239), (18, 14, 18)),
        ("M4 base nut", "Right link", (128, 15.5, -239), (18, 9, 18)),
    ]:
        p = parts[source]
        result[name] = Part(name, p.color, p.solid ^ box(extent, center), up=p.up)
    return result


def oriented(part, x, y, spin=0):
    mesh = geometry(part)
    angles = {
        "y": (1, [1, 0, 0]),
        "-y": (-1, [1, 0, 0]),
        "x": (-1, [0, 1, 0]),
        "-x": (1, [0, 1, 0]),
    }
    sign, axis = angles[part.up]
    mesh.apply_transform(tm.transformations.rotation_matrix(sign * np.pi / 2, axis))
    if spin:
        mesh.apply_transform(
            tm.transformations.rotation_matrix(np.radians(spin), [0, 0, 1])
        )
    return mesh.apply_translation(
        [x, y, 0] - mesh.bounds.mean(axis=0) * [1, 1, 0] - [0, 0, mesh.bounds[0, 2]]
    )


def arrange(parts, layout):
    scene = tm.Scene()
    for name, *place in layout:
        mesh = oriented(parts[name], *place)
        scene.add_geometry(mesh, geom_name=name, node_name=name)
    return scene


def neutral(directory, version):
    parts = with_samples(design(version).printed())
    directory.mkdir(parents=True, exist_ok=True)
    for name, layout in layouts(version).items():
        scene = arrange(parts, layout)
        scene.export(directory / (name + ".3mf"))


def previews(project, folder, name):
    """Add thumbnails after a headless export when matching renders are available."""
    with ZipFile(project) as source:
        files = {key: source.read(key) for key in source.namelist()}
    for dimension, suffix in [(512, ""), (128, "_small")]:
        files[f"Metadata/plate_1{suffix}.png"] = (
            folder / f"{name}-{dimension}.png"
        ).read_bytes()
    with ZipFile(project, "w", compression=ZIP_DEFLATED) as target:
        for path, data in files.items():
            target.writestr(path, data)


def studio(cli, settings, folder, thumbnails, version, only=None):
    process = json.loads((settings / "process.json").read_text())
    process.update(
        wall_loops="3",
        top_shell_layers="4",
        bottom_shell_layers="4",
        sparse_infill_density="10%",
        sparse_infill_pattern="gyroid",
        enable_support="0",
        brim_type="no_brim",
        curr_bed_type="Textured PEI Plate",
    )
    (folder / "data").mkdir(exist_ok=True)
    args = [str(cli), "--datadir", str(folder / "data")]
    out = HERE / "Print" / version
    out.mkdir(parents=True, exist_ok=True)
    for name in layouts(version):
        if only and name not in only:
            continue
        # Use the finer profile on the boom for the transverse nut slots.
        custom = process.copy()
        if name in ("01-Tray", "02-Arm"):
            custom.update(wall_generator="arachne")
        if name == "02-Arm":
            custom.update(
                layer_height="0.16",
                top_shell_layers="6",
                bottom_shell_layers="5",
                infill_direction="0",
            )
        (folder / "process.json").write_text(json.dumps(custom))
        dest = folder / name
        dest.mkdir(exist_ok=True)
        project = out / ("P1S-" + name + ".3mf")
        for stage, params in [
            (
                "export",
                [
                    "--load-settings",
                    f"{settings}/machine.json;{folder}/process.json",
                    "--load-filaments",
                    str(settings / "filament.json"),
                    "--orient",
                    "0",
                    "--arrange",
                    "0",
                    "--export-3mf",
                    str(project),
                    str(folder / (name + ".3mf")),
                ],
            ),
            ("slice", ["--outputdir", str(dest), "--slice", "0", str(project)]),
        ]:
            if stage == "slice" and thumbnails:
                previews(project, thumbnails, name)
            with (dest / (stage + ".log")).open("w") as log:
                subprocess.run(
                    args + params,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    cwd=folder,
                    check=True,
                )
        summary = json.loads((dest / "result.json").read_text())
        plate = summary["sliced_plates"][0]
        if summary["return_code"] or plate["warning_message"]:
            raise ValueError(summary)
        print(
            name,
            round(plate["filaments"][0]["total_used_g"], 2),
            "g",
            round(plate["total_predication"] / 60),
            "min",
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--studio", type=Path)
    parser.add_argument("--only", nargs="+", choices=list(LAYOUTS))
    parser.add_argument("--settings", type=Path)
    parser.add_argument("--thumbnails", type=Path)
    args = parser.parse_args()
    if args.studio and not args.settings:
        parser.error("--studio needs --settings")
    for version in VERSIONS:
        directory = (args.folder / version).resolve()
        neutral(directory, version)
        if args.studio:
            studio(
                args.studio.resolve(),
                args.settings.resolve(),
                directory,
                args.thumbnails / version if args.thumbnails else None,
                version,
                args.only,
            )
