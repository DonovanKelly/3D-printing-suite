"""Check both print and assembly geometry in the fully open pose."""

import numpy as np
import trimesh as tm
from scipy.spatial import ConvexHull
from trimesh.transformations import rotation_matrix as rotate

from level import AXIS, BASE_Z, HERE, NAME, RISE, SEAM, TOP_Z, slim

# Importing level puts the earlier case generators on the module path.
# isort: split
from verify_nested import check_locked, check_rim
from verify_twin import check, hardware


def fasteners():
    for label, mesh in hardware(inset=slim.INSET, drop=slim.DROP):
        if label not in ("Handle pin", "Pivot nut"):
            mesh.apply_translation([0, 0, RISE])
        yield label, mesh


def check_table():
    parts = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    assert np.isclose(SEAM - BASE_Z, TOP_Z - SEAM)
    upper = [parts["Lid"], parts["Handle"]]
    lower = [parts["Cradle"], parts["Slide"], parts["Clamp"]]
    for label, mesh in fasteners():
        (upper if label in ("Handle pin", "Pivot nut") else lower).append(mesh)
    turn = rotate(-np.pi, [1, 0, 0], AXIS)
    for name, items in (("Cradle", lower), ("Lid", upper)):
        shell = tm.util.concatenate(items)
        if name == "Lid":
            # The minimum of a linear projection is on the silhouette.
            yz = shell.vertices[:, 1:]
            y, z = yz[ConvexHull(yz).vertices].T
            a = np.deg2rad(np.arange(0, 180.001, 0.05))
            gap = SEAM - BASE_Z + np.outer(np.cos(a), z - SEAM) - np.outer(np.sin(a), y - AXIS[1])
            assert gap.min() > -0.001 and gap[:-1].min() > 0
            shell.apply_transform(turn)
        on_bed = np.all(abs(shell.triangles[:, :, 2] - BASE_Z) < 0.001, axis=1)
        area = shell.area_faces[on_bed].sum()
        assert area > 8000 and abs(shell.bounds[0, 2] - BASE_Z) < 0.001
        print(name, "table contact at 180° (mm²)", round(area, 1))


if __name__ == "__main__":
    check_table()
    for printed in (False, True):
        check_rim(printed, HERE, NAME, RISE)
    check_locked(HERE, NAME, RISE)
    check(HERE, NAME, slim.INSET, slim.DROP, rise=RISE, limit=180)
