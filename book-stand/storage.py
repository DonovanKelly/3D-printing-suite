"""Rigid motions from the working position to the storage position."""

from math import radians

import numpy as np
from trimesh.transformations import rotation_matrix

from model import DEFAULT, INCH, POST_Z, UPPER


def module(p, version):
    name = p.name
    if p.group == "phone":
        return "phone"
    if name == "Shoe" or name.startswith("Height "):
        return "post"
    if p.group == "lift":
        return "arm"
    if name.startswith(("Lower", "Middle", "Upper", "Splice")):
        return "stem" if version == "Pack" and name == "Lower" else "post"
    if name.startswith(("Left", "Right")):
        side, kind, *_ = name.split()
        if kind == "wing":
            return side + " wing" if version == "Pack" else "rail"
        if kind == "link":
            return "rail"
        return side
    return "rail"


def grouping(s, version):
    groups = {k: module(p, version) for k, p in s.parts.items() if p.group != "phone"}
    # A hinge screw stays on its fixed member when the foot pivots.
    for j in s.joints:
        if j.second.endswith(" wing") and j.first.endswith(" heel"):
            for kind in [" screw", " nut"]:
                groups[j.name + kind] = "rail"
    return groups


def fold_pose(angle, setting=DEFAULT):
    def about(y, z):
        return rotation_matrix(-radians(angle), (1, 0, 0), point=(0, y, z))

    return {
        "Left": about(18, -249),
        "Right": about(18, -249),
        "arm": about(setting * INCH + UPPER, POST_Z),
        "rail": np.eye(4),
        "post": np.eye(4),
    }


def corners(p, setting=DEFAULT):
    a, b = np.array(p.solid.bounding_box()).reshape((2, 3))
    if p.group != "base":
        a[1] += setting * INCH
        b[1] += setting * INCH
    return np.array(
        [
            [x, y, z, 1.0]
            for x in [a[0], b[0]]
            for y in [a[1], b[1]]
            for z in [a[2], b[2]]
        ]
    ).T


def bounds(s, groups, poses):
    boxes = {}
    for k, m in groups.items():
        points = (poses[m] @ corners(s.parts[k]))[:3]
        boxes.setdefault(m, []).append(points)
    for m, points in boxes.items():
        q = np.hstack(points)
        boxes[m] = np.array([q.min(axis=1), q.max(axis=1)])
    return boxes


def storage_pose(s, version):
    groups = grouping(s, version)
    if version == "Fold":
        return groups, fold_pose(90)
    # Place each rigid section by the lower left corner of its bounding box.
    # X is the long edge of the shelf. Y is the layer height in the stack.
    along = rotation_matrix(radians(90), (0, 1, 0))
    flat = rotation_matrix(radians(-90), (0, 0, 1))
    poses = {
        "rail": np.eye(4),
        "Left": along,
        "Right": along,
        "post": flat,
        "arm": along,
    }
    if version == "Shelf":
        layout = {
            "rail": (0, 0, 0),
            "arm": (0, 0, 91),
            "Left": (0, 0, 310),
            "Right": (0, 49, 310),
            "post": (0, 98, 310),
        }
    else:
        poses.update({"Left wing": np.eye(4), "Right wing": np.eye(4), "stem": flat})
        layout = {
            "Left": (0, 0, 0),
            "Right": (0, 0, 43),
            "post": (0, 0, 86),
            "Left wing": (0, 0, 161),
            "Right wing": (0, 0, 236),
            "stem": (232, 0, 161),
            "rail": (0, 49, 219),
            "arm": (0, 49, 0),
        }
    for m, (lo, _) in bounds(s, groups, poses).items():
        poses[m] = poses[m].copy()
        poses[m][:3, 3] = layout[m] - lo
    return groups, poses


def generate():
    import json
    from pathlib import Path

    from model import VERSIONS, design

    result = {}
    for version in VERSIONS:
        s = design(version)
        groups, poses = storage_pose(s, version)
        data = {
            s.parts[k].group + "_" + k.replace(" ", "_"): m for k, m in groups.items()
        }
        result[version] = {
            "groups": data,
            "matrices": {m: matrix.round(7).tolist() for m, matrix in poses.items()},
        }
    Path(__file__).with_name("poses.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )


if __name__ == "__main__":
    generate()
