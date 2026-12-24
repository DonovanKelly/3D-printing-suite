"""Check the exported solid against the flat foot and the required lift."""

import json
import math
import unittest
from pathlib import Path
from zipfile import ZipFile

import cadquery as cq
import trimesh

from riser import profile, riser


class RiserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name("riser.step")
        cls.part = cq.importers.importStep(str(path)).val()

    def test_export_matches_one_valid_solid(self):
        self.assertTrue(self.part.isValid())
        self.assertEqual(len(self.part.Solids()), 1)
        source = riser().val()
        self.assertAlmostEqual(self.part.cut(source).Volume(), 0, places=5)
        self.assertAlmostEqual(source.cut(self.part).Volume(), 0, places=5)

    def test_foot_stops_at_two_and_a_quarter_inches(self):
        floor = self.part.BoundingBox().zmin
        height = floor + 2.25 * 25.4
        foot = cq.Solid.makeCylinder(11.5, 25, (0, 0, height))
        self.assertAlmostEqual(self.part.intersect(foot).Volume(), 0)
        # The first 0.1 mm below the stop must contact the whole bearing ring.
        lower = foot.translate((0, 0, -0.1))
        expected = math.pi * (11.5**2 - 8**2) * 0.1
        self.assertAlmostEqual(self.part.intersect(lower).Volume(), expected, places=5)
        self.assertAlmostEqual(self.part.BoundingBox().zmax - height, 16.2)

    def test_socket_clearance_and_open_center(self):
        socket = cq.Solid.makeCylinder(12, 20, (0, 0, 57.15))
        self.assertAlmostEqual(self.part.intersect(socket).Volume(), 0)
        oversize = cq.Solid.makeCylinder(12.01, 20, (0, 0, 57.15))
        self.assertGreater(self.part.intersect(oversize).Volume(), 0)
        through = cq.Solid.makeCylinder(8, 80)
        self.assertAlmostEqual(self.part.intersect(through).Volume(), 0)

    def test_wall_and_flared_base(self):
        self.assertAlmostEqual(self.part.BoundingBox().xlen, 34)
        self.assertAlmostEqual(self.part.BoundingBox().ylen, 34)
        for z in (10, 35, 65):
            section = cq.Solid.makeCylinder(20, 1, (0, 0, z))
            self.assertAlmostEqual(
                self.part.intersect(section).Volume(), math.pi * (13.5**2 - 12**2)
            )

    def test_four_upright_risers_on_one_plate(self):
        path = Path(__file__).with_name("Four-Risers-24mm-P1S.3mf")
        with ZipFile(path) as project:
            settings = json.loads(project.read("Metadata/project_settings.config"))
        self.assertEqual(settings["printer_model"], "Bambu Lab P1S")
        self.assertEqual(settings["nozzle_diameter"], ["0.4"])
        self.assertEqual(settings["filament_type"], ["PLA"])
        self.assertEqual(settings["enable_support"], "0")
        first = float(settings["initial_layer_print_height"])
        self.assertAlmostEqual(first + 211 * float(settings["layer_height"]), 57.15)

        meshes = trimesh.load_scene(path).dump()
        self.assertEqual(len(meshes), 4)
        centers = []
        for mesh in meshes:
            self.assertTrue(mesh.is_volume)
            self.assertEqual(mesh.euler_number, 0)
            self.assertAlmostEqual(mesh.volume, self.part.Volume(), delta=2)
            cx, cy, _ = mesh.bounds.mean(axis=0)
            centers.append((cx, cy))
            section = {
                (round(math.hypot(x - cx, y - cy), 3), round(z, 3))
                for x, y, z in mesh.vertices
            }
            for r, h in profile():
                self.assertIn((round(r, 3), round(h, 3)), section)
        self.assertCountEqual(centers, [(108, 108), (148, 108), (108, 148), (148, 148)])
