import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from app import threemf

SLICE_INFO = """<?xml version="1.0" encoding="UTF-8"?>
<config>
  <header><header_item key="X-BBL-Client-Type" value="slicer"/></header>
  <plate>
    <metadata key="index" value="1"/>
    <metadata key="printer_model_id" value="N7"/>
    <metadata key="prediction" value="6120"/>
    <metadata key="weight" value="38.42"/>
    <object identify_id="1" name="Model" skipped="false"/>
    <filament id="1" tray_info_idx="GFA00" type="PLA" color="#FFFFFF" used_m="9.1" used_g="30.2"/>
    <filament id="3" tray_info_idx="GFG00" type="PETG" color="#ff0000ff" used_m="2.7" used_g="8.22"/>
    <warning msg="Objekt je blízko okraje" level="1" error_code="1"/>
  </plate>
  <plate>
    <metadata key="index" value="2"/>
    <metadata key="prediction" value="60"/>
    <metadata key="weight" value="1.0"/>
    <filament id="1" type="PLA" color="#000000" used_g="1.0"/>
  </plate>
</config>"""

GOOD_SETTINGS = {
    "filament_vendor": ["Bambu Lab", "Bambu Lab", "Generic"],
    "filament_ids": ["GFA00", "GFA00", "GFG99"],
    "machine_start_gcode": "M140 S0\n;gcode_claim_action : 1\nG28",
    "printer_model": "Bambu Lab P2S",
}


def make_3mf(path, slice_info=SLICE_INFO, settings=None, extra=None):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("Metadata/slice_info.config", slice_info)
        zf.writestr("Metadata/project_settings.config", json.dumps(GOOD_SETTINGS if settings is None else settings))
        zf.writestr("Metadata/plate_1.gcode", "G28")
        zf.writestr("Metadata/plate_1.png", b"\x89PNG-one")
        zf.writestr("Metadata/pick_1.png", b"\x89PNG-pick")
        for k, v in (extra or {}).items():
            zf.writestr(k, v)


class Safety(unittest.TestCase):
    def test_missing_plate_gcode_blocks(self):
        buf = io.BytesIO()
        make_3mf(buf)
        out = io.BytesIO()
        with zipfile.ZipFile(buf) as src, zipfile.ZipFile(out, "w") as dst:
            for n in src.namelist():
                if n != "Metadata/plate_1.gcode":
                    dst.writestr(n, src.read(n))
        res = threemf.analyse(out, 1)
        self.assertTrue(any("G-code desky 1" in b for b in res["blocking"]), res["blocking"])

    def test_oversized_entry_refused(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("Metadata/model_settings.config", b"0" * (threemf.MAX_ENTRY + 1))
        with self.assertRaises(ValueError):
            threemf.count_plates(buf)


class SliceInfo(unittest.TestCase):
    def test_parse_plate1(self):
        info = threemf.parse_slice_info(SLICE_INFO, 1)
        self.assertEqual(info["time_s"], 6120)
        self.assertEqual(info["weight_g"], 38.42)
        self.assertEqual([f["id"] for f in info["filaments"]], [1, 3])
        self.assertEqual(info["filaments"][1]["color"], "#FF0000")
        self.assertEqual(info["filaments"][1]["used_g"], 8.22)
        self.assertEqual(info["filaments"][0]["tray_info_idx"], "GFA00")
        self.assertEqual(info["warnings"], ["Objekt je blízko okraje"])
        self.assertEqual(info["model_id"], "N7")

    def test_parse_plate2(self):
        info = threemf.parse_slice_info(SLICE_INFO, 2)
        self.assertEqual(info["time_s"], 60)

    def test_missing_plate(self):
        with self.assertRaises(ValueError):
            threemf.parse_slice_info(SLICE_INFO, 5)


class Checks(unittest.TestCase):
    def info(self):
        return threemf.parse_slice_info(SLICE_INFO, 1)

    def test_ok(self):
        self.assertEqual(threemf.check_output(self.info(), GOOD_SETTINGS), [])

    def test_undefined_vendor(self):
        s = dict(GOOD_SETTINGS, filament_vendor=["Bambu Lab", "Bambu Lab", "(Undefined)"])
        self.assertTrue(any("filament_vendor" in b for b in threemf.check_output(self.info(), s)))
        s = dict(GOOD_SETTINGS, filament_vendor=[])
        self.assertTrue(any("filament_vendor" in b for b in threemf.check_output(self.info(), s)))

    def test_vendor_of_unused_slot_ignored(self):
        s = dict(GOOD_SETTINGS, filament_vendor=["Bambu Lab", "(Undefined)", "Generic"])
        self.assertEqual(threemf.check_output(self.info(), s), [])

    def test_empty_ids(self):
        s = dict(GOOD_SETTINGS, filament_ids=[])
        self.assertTrue(any("filament_ids" in b for b in threemf.check_output(self.info(), s)))

    def test_claim_action(self):
        s = dict(GOOD_SETTINGS, machine_start_gcode="G28")
        self.assertTrue(any("gcode_claim_action" in b for b in threemf.check_output(self.info(), s)))

    def test_zero_grams(self):
        info = self.info()
        info["filaments"][0]["used_g"] = 0
        self.assertTrue(any("nulovou" in b for b in threemf.check_output(info, GOOD_SETTINGS)))

    def test_too_many_filaments(self):
        info = self.info()
        info["filaments"] = [dict(info["filaments"][0], id=i) for i in range(1, 6)]
        self.assertTrue(any("5 filamentů" in b for b in threemf.check_output(info, GOOD_SETTINGS)))

    def test_printer_problem(self):
        self.assertIsNone(threemf.printer_problem({"model_id": "N7"}, {}))
        self.assertIsNotNone(threemf.printer_problem({"model_id": "N2S"}, {}))
        self.assertIsNotNone(threemf.printer_problem({}, {"printer_model": "Bambu Lab A1"}))
        self.assertIsNone(threemf.printer_problem({}, {}))


class Files(unittest.TestCase):
    def test_analyse(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "out.3mf"
            make_3mf(p)
            res = threemf.analyse(p, 1)
            self.assertEqual(res["blocking"], [])
            self.assertEqual(res["preview"], b"\x89PNG-one")
            self.assertEqual(res["info"]["time_s"], 6120)
            p2 = Path(d) / "bad.3mf"
            make_3mf(p2, settings={})
            self.assertTrue(threemf.analyse(p2, 1)["blocking"])

    def test_count_plates(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.3mf"
            make_3mf(p, extra={"Metadata/plate_3.png": b"x", "Metadata/plate_2.json": b"{}"})
            self.assertEqual(threemf.count_plates(p), 3)
            q = Path(d) / "plain.3mf"
            with zipfile.ZipFile(q, "w") as zf:
                zf.writestr("3D/3dmodel.model", "<model/>")
            self.assertEqual(threemf.count_plates(q), 1)

    def test_slugify(self):
        self.assertEqual(threemf.slugify("Držák na šrouby (v2) / Škoda"), "drzak-na-srouby-v2-skoda")
        self.assertEqual(threemf.slugify("!!!"), "model")
        self.assertLessEqual(len(threemf.slugify("a" * 200)), 40)


if __name__ == "__main__":
    unittest.main()


class PlateContents(unittest.TestCase):
    def test_plate_png_and_objects(self):
        import tempfile, zipfile
        from pathlib import Path
        cfg = """<config>
  <object id="2"><metadata key="name" value="Věž"/></object>
  <object id="5"><metadata key="name" value="Podstavec"/></object>
  <plate><metadata key="plater_id" value="1"/><model_instance><metadata key="object_id" value="2"/></model_instance></plate>
  <plate><metadata key="plater_id" value="2"/><model_instance><metadata key="object_id" value="5"/></model_instance>
    <model_instance><metadata key="object_id" value="2"/></model_instance></plate>
</config>"""
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.3mf"
            with zipfile.ZipFile(p, "w") as zf:
                zf.writestr("Metadata/model_settings.config", cfg)
                zf.writestr("Metadata/plate_2.png", b"\x89PNG-two")
            self.assertEqual(threemf.plate_objects(p, 2), ["Podstavec", "Věž"])
            self.assertEqual(threemf.plate_objects(p, 1), ["Věž"])
            self.assertEqual(threemf.plate_objects(p, 9), [])
            self.assertEqual(threemf.plate_png(p, 2), b"\x89PNG-two")
            self.assertIsNone(threemf.plate_png(p, 1))  # no fallback to another plate
