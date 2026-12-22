"""Verify the shell reduction and exercise both versions of the pump."""

import numpy as np
import trimesh as tm

from slim import DROP, HERE, INSET, LIFT, NAME, WALL


def check_shells():
    assembly = tm.load_scene(HERE / (NAME + ".3mf"))
    assert np.allclose(assembly.extents, [157.6, 146.85, 140.7], atol=0.03)
    cradle, lid = (assembly.geometry[k] for k in ("Cradle", "Lid"))
    for side in (-1, 1):
        # Probe the floor away from the pump feet, then both waist bands.
        floor, _, _ = cradle.ray.intersects_location([[side * 22, 10, 10]], [[0, 0, -1]])
        assert np.allclose(np.sort(floor[:, 2]), [LIFT, 3], atol=0.01)
        for mesh, height in ((cradle, 55), (lid, 72)):
            wall, _, _ = mesh.ray.intersects_location([[side * 55, 0, height]], [[side, 0, 0]])
            assert len(wall) == 2 and np.isclose(np.ptp(wall[:, 0]), WALL, atol=0.03)

    # Check the outer walls in print orientation. Isolate the front rail,
    # hinges, handle, driver openings and scoop from the smooth shell.
    for name, mesh, up in (("Cradle", cradle, 1), ("Lid", lid, -1)):
        x, y, z = mesh.triangles_center.T
        nx, ny, nz = mesh.face_normals.T
        exterior = (nx * x + ny * y > 0) & (np.hypot(np.maximum(abs(x) - 18, 0), y) > 41)
        exterior &= ~((y < -59) & (abs(x) < 29) & (z <= 90))
        exterior &= ~((y > 50) & (abs(x) < 51) & (z > 41) & (z < 89))
        exterior &= ~((abs(x) <= 17) & (y < -34) & (z >= 127.44 - DROP))
        exterior &= ~((abs(x) < 67) & (y > -40) & (y < 14.31) & (z > 130.95 - DROP))
        shallowest = np.degrees(np.arccos(-up * nz[exterior])).min()
        print(name, "minimum wall angle above print bed", round(shallowest, 1))
        assert shallowest >= 45


if __name__ == "__main__":
    from verify_twin import check

    check_shells()
    check(HERE, NAME, INSET, DROP)
