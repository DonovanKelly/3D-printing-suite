"""Verify the revised lid on the original case and preprint sample."""

import tempfile
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh as tm
from build import HERE, LID, NAME, RAIL

import verify


def profile(mesh, x, h):
    hit = mesh.section([1, 0, 0], [x, 0, 0])
    area = sh.Polygon()
    for poly in hit.discrete:
        area = area.symmetric_difference(sh.Polygon(poly[:, 1:] * [-1, 1] - [61.5, 68]).buffer(0))
    rail = area.intersection(sh.LineString([(4, h), (9, h)]))
    roof = area.intersection(sh.LineString([(6, 5), (6, 13)]))
    return np.array([rail.bounds[0], rail.bounds[2], roof.bounds[3]])


def main():
    parent = HERE.parent
    old = tm.load_scene(parent / "W1-Case.3mf").geometry
    new = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    for key in ["Cradle", "Slide", "Clamp", "Handle"]:
        for attr in ["vertices", "faces"]:
            assert np.array_equal(getattr(old[key], attr), getattr(new[key], attr))
    print("Original cradle, slider, clamp and handle identical.")
    lid = new["Lid"]
    for x in [-24.0, -7.0, -1.91, -1.0, -0.41]:
        expected = np.array([5.45, 6.90, 9.05]) + max(0, x + 1.9) * np.array([0.18, -0.2, -0.32])
        shape = profile(lid, x, 8)
        print("x, inner, outer, height mm", x, shape.round(3))
        assert np.allclose(shape, expected, atol=0.003)
    assert np.allclose(profile(old["Lid"], -10, 8), [5.4, 7, 9.25], atol=0.003)
    assert np.allclose(lid.bounds - old["Lid"].bounds, [[0, 0.1, 0], [0, 0, 0]], atol=0.001)
    for p in [RAIL, LID]:
        m = tm.load(HERE / (p + ".3mf"), force="mesh")
        other = tm.load(HERE / (p + ".stl"), force="mesh")
        assert m.is_volume and m.body_count == 1 and other.is_volume
        assert np.allclose(m.extents, other.extents, atol=0.001) and abs(m.bounds[0, 2]) < 1e-4
    # Original sample wall cut at Z=85 and both test foot backs at Y=-49.
    sample = tm.load(HERE / (RAIL + ".3mf"), force="mesh")
    sample.apply_translation([-128, -128, 0])
    sample.apply_transform(tm.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    sample.apply_translation([0, -58.7, 85])
    assert np.allclose(sample.bounds, [[-30, -68.4, 68], [30, -49, 85]], atol=0.001)
    for x in [-12, -1, -0.44]:
        assert np.allclose(profile(sample, x, 8), profile(lid, x, 8), atol=0.002)
    print("Sample matches the lid and fits the original test footprint.")
    # Exercise the production collision tests against this revision.
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        (temp / "parts").mkdir()
        (temp / "W1-Case.3mf").symlink_to(HERE / (NAME + ".3mf"))
        for key in old:
            source = HERE / (LID + ".3mf") if key == "Lid" else parent / "parts" / (key + ".3mf")
            (temp / "parts" / (key + ".3mf")).symlink_to(source)
        verify.HERE = temp
        verify.check(parent.parent / "v4" / "Zomee-W1.3mf")


if __name__ == "__main__":
    main()
