"""Cut a mating pair straight from the front right rim, on small print feet."""

import numpy as np
import trimesh as tm
from trimesh.transformations import rotation_matrix as rotate
from trimesh.transformations import translation_matrix as shift

from nested import HERE, MID, NAME, TRACK, point


def samples():
    original = tm.load_scene(HERE / (NAME + ".3mf")).geometry
    center = [*point(1, -1, TRACK, MID), 0]
    local = rotate(np.radians(MID - 90), [0, 0, 1]) @ shift(-np.array(center))
    for body, name, height in (("Cradle", "Socket", 58), ("Lid", "Tongue", 75.6)):
        piece = original[body].copy().apply_transform(local)
        if body == "Lid":
            piece.apply_transform(rotate(np.pi, [1, 0, 0], [0, 0, height]))
        piece.apply_translation([0, 0, -height])
        bounds = tm.creation.box([18, 9, 14]).apply_translation([0, 0, 7.5])
        sample = piece.intersection(bounds, engine="manifold")
        assert sample.body_count == 1 and sample.is_volume
        foot = tm.creation.box([21, 10, 1.4]).apply_translation([0, 0, 0.7])
        whole = sample.union(foot, engine="manifold")
        assert whole.body_count == 1 and whole.is_volume
        yield name, whole


if __name__ == "__main__":
    plate = tm.Scene()
    for (name, part), x in zip(samples(), [111, 145]):
        print(name, part.bounds, part.volume)
        part.apply_translation([x, 128, 0])
        plate.add_geometry(part, geom_name=name, node_name=name)
    plate.export(HERE / "Rim-fit.3mf")
