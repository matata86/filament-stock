import io
import unittest

from app import slicer, threemf
from tests.test_threemf import GOOD_SETTINGS, make_3mf

FOREIGN = {
    "printer_model": "Bambu Lab X1 Carbon", "printer_settings_id": "Bambu Lab X1 Carbon 0.4 nozzle",
    "layer_height": "0.2", "wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",
    "enable_support": "1", "outer_wall_speed": ["200"], "default_acceleration": ["10000"],
    "filament_type": ["PLA", "PETG", "XYZ"], "filament_colour": ["#FF0000", "#00FF00"],
}


class Decision(unittest.TestCase):
    def test_is_foreign(self):
        self.assertTrue(threemf.is_foreign(FOREIGN))
        self.assertTrue(threemf.is_foreign({"printer_settings_id": "Bambu Lab A1 0.4 nozzle"}))
        self.assertFalse(threemf.is_foreign(GOOD_SETTINGS))
        self.assertFalse(threemf.is_foreign({"printer_settings_id": "Bambu Lab P2S 0.4 nozzle"}))
        self.assertFalse(threemf.is_foreign({}))  # unknown printer: as designed

    def test_foreign_settings_from_file(self):
        buf = io.BytesIO()
        make_3mf(buf, settings=FOREIGN)
        self.assertEqual(threemf.foreign_settings(buf)["printer_model"], "Bambu Lab X1 Carbon")
        buf = io.BytesIO()
        make_3mf(buf)
        self.assertIsNone(threemf.foreign_settings(buf))
        self.assertIsNone(threemf.foreign_settings(io.BytesIO(b"not a zip")))


class Layers(unittest.TestCase):
    def test_nearest_preset(self):
        for raw, name in (("0.2", "0.20mm"), ("0.20", "0.20mm"), ("0.08", "0.08mm"), ("0.12", "0.12mm"),
                          ("0.16", "0.16mm"), ("0.24", "0.24mm"), ("0.28", "0.28mm"), ("0.15", "0.16mm"),
                          ("0.3", "0.28mm"), ("0.05", "0.08mm"), (0.27, "0.28mm"), (["0.12"], "0.12mm"),
                          (None, "0.20mm"), ("", "0.20mm"), ("abc", "0.20mm")):
            self.assertEqual(slicer.process_stub(raw)["name"], f"{name} Standard @BBL P2S", raw)


class Stubs(unittest.TestCase):
    def test_default_profiles_for_stl(self):
        p = slicer.default_profiles("PETG", "#112233")
        self.assertEqual(p["printer"]["name"], "Bambu Lab P2S 0.4 nozzle")
        self.assertEqual(p["process"], {"name": "0.20mm Standard @BBL P2S", "inherits": "0.20mm Standard @BBL P2S",
                                        "from": "system", "type": "process"})
        self.assertEqual(len(p["filaments"]), 1)
        self.assertEqual(p["filaments"][0]["name"], "Generic PETG @BBL P2S")
        self.assertEqual(p["filaments"][0]["filament_colour"], ["#112233"])

    def test_project_profiles_overrides(self):
        p, warn = slicer.project_profiles(FOREIGN)
        proc = p["process"]
        self.assertEqual(proc["name"], "0.20mm Standard @BBL P2S")
        self.assertEqual((proc["wall_loops"], proc["sparse_infill_density"], proc["sparse_infill_pattern"],
                          proc["enable_support"]), ("3", "15%", "gyroid", "1"))
        self.assertNotIn("outer_wall_speed", proc)       # speeds and accelerations belong to the other printer
        self.assertNotIn("default_acceleration", proc)
        self.assertNotIn("top_shell_layers", proc)       # absent in project = no override
        self.assertEqual(p["printer"]["name"], "Bambu Lab P2S 0.4 nozzle")
        self.assertIn("Bambu Lab X1 Carbon", warn)
        self.assertIn("vrstva 0.2 mm", warn)
        self.assertIn("stěny 3", warn)
        self.assertIn("výplň 15%", warn)

    def test_list_values_keep_shape(self):
        p, _ = slicer.project_profiles({**FOREIGN, "top_shell_layers": ["5"]})
        self.assertEqual(p["process"]["top_shell_layers"], ["5"])

    def test_filament_count_and_types(self):
        p, warn = slicer.project_profiles(FOREIGN)
        self.assertEqual([f["name"] for f in p["filaments"]],
                         ["Generic PLA @BBL P2S", "Generic PETG @BBL P2S", "Generic PLA @BBL P2S"])
        self.assertEqual(p["filaments"][0]["filament_colour"], ["#FF0000"])
        self.assertEqual(p["filaments"][1]["filament_colour"], ["#00FF00"])
        self.assertNotIn("filament_colour", p["filaments"][2])  # project has no 3rd colour
        self.assertIn("XYZ", warn)                              # unknown type warned, falls back to PLA
        p1, warn1 = slicer.project_profiles({**FOREIGN, "filament_type": ["ABS"], "filament_colour": ["#000000"]})
        self.assertEqual(len(p1["filaments"]), 1)
        self.assertEqual(p1["filaments"][0]["name"], "Generic ABS @BBL P2S")
        self.assertNotIn("Neznámý", warn1)

    def test_missing_filament_info_gives_one_pla(self):
        p, _ = slicer.project_profiles({"printer_model": "Bambu Lab A1"})
        self.assertEqual([f["name"] for f in p["filaments"]], ["Generic PLA @BBL P2S"])
        self.assertEqual(p["process"]["name"], "0.20mm Standard @BBL P2S")


if __name__ == "__main__":
    unittest.main()
