"""Printer autodetection from the HA registries (English entity ids, as on an English HA install)."""
import unittest

from app import i18n
from app.entities import NoPrinter, build


def ent(eid, tk, dev, uid="", platform="bambu_lab", disabled=None):
    return {"entity_id": eid, "translation_key": tk, "device_id": dev, "unique_id": uid or eid,
            "platform": platform, "disabled_by": disabled}


DEVICES = [
    {"id": "other", "identifiers": [["mqtt", "x"]], "via_device_id": None, "name": "Some plug"},
    {"id": "p1", "identifiers": [["bambu_lab", "01P00A000000001"]], "via_device_id": None, "name": "X1C"},
    {"id": "p2", "identifiers": [["bambu_lab", "22E8XX000000002"]], "via_device_id": None, "name": "P2S",
     "name_by_user": "Workshop P2S"},
    {"id": "p2-ht", "identifiers": [["bambu_lab", "22E8XX000000002_AMS_HT_1"]], "via_device_id": "p2",
     "name": "P2S_AMS_HT_1"},
    {"id": "p2-ams", "identifiers": [["bambu_lab", "22E8XX000000002_AMS_1"]], "via_device_id": "p2",
     "name": "P2S_AMS_1"},
]
ENTITIES = [
    ent("sensor.x1c_print_status", "print_status", "p1"),
    ent("sensor.p2s_print_status", "print_status", "p2"),
    ent("sensor.p2s_print_progress", "print_progress", "p2"),
    ent("camera.p2s_camera", "camera", "p2"),
    ent("image.p2s_cover_image", "cover_image", "p2"),
    ent("button.p2s_pause_printing", "pause", "p2"),
    ent("sensor.p2s_nozzle_temperature", "nozzle_temp", "p2", disabled="user"),
    ent("sensor.p2s_ams_ht_1_tray_1", "tray", "p2-ht", "22E8XX000000002_AMS_HT_1_tray_1"),
    ent("sensor.p2s_ams_1_humidity", "humidity", "p2-ams"),
] + [ent(f"sensor.p2s_ams_1_tray_{n}", "tray", "p2-ams", f"22E8XX000000002_AMS_1_tray_{n}") for n in (1, 2, 4)] + [
    ent(f"sensor.filament_stock_ams_1_tray_{n}", "slot", "fs", f"entry1_slot_ams_1_tray_{n}", "filament_stock")
    for n in (1, 3)]


class Build(unittest.TestCase):
    def test_first_printer_without_serial(self):
        pe = build(DEVICES, ENTITIES)
        self.assertEqual((pe.serial, pe.device_id, pe.name), ("01P00A000000001", "p1", "X1C"))
        self.assertEqual(pe.trays, [""] * 4)

    def test_serial_picks_printer_and_maps_english_ids(self):
        pe = build(DEVICES, ENTITIES, "22e8xx000000002")
        self.assertEqual((pe.serial, pe.device_id, pe.name), ("22E8XX000000002", "p2", "Workshop P2S"))
        self.assertEqual(pe.get("sensor", "print_progress"), "sensor.p2s_print_progress")
        self.assertEqual(pe.get("camera", "camera"), "camera.p2s_camera")
        self.assertEqual(pe.get("image", "cover_image"), "image.p2s_cover_image")
        self.assertEqual(pe.get("button", "pause"), "button.p2s_pause_printing")
        self.assertEqual(pe.get("sensor", "nozzle_temp"), "")  # disabled entity is skipped
        # plain AMS wins over AMS HT, slot 3 has no tray entity
        self.assertEqual(pe.trays, ["sensor.p2s_ams_1_tray_1", "sensor.p2s_ams_1_tray_2", "",
                                    "sensor.p2s_ams_1_tray_4"])
        self.assertEqual(pe.ams, {"humidity": "sensor.p2s_ams_1_humidity"})
        self.assertEqual(pe.stock, ["sensor.filament_stock_ams_1_tray_1", "", "sensor.filament_stock_ams_1_tray_3", ""])

    def test_unknown_serial_and_no_printer(self):
        with self.assertRaises(NoPrinter):
            build(DEVICES, ENTITIES, "NOPE")
        with self.assertRaises(NoPrinter):
            build(DEVICES[:1], ENTITIES)


class Translate(unittest.TestCase):
    def test_languages(self):
        msg = "No printer with serial {serial} found in ha-bambulab."
        self.assertEqual(i18n.tr(msg, "en", serial="A"), "No printer with serial A found in ha-bambulab.")
        self.assertIn("A", i18n.tr(msg, "de-DE", serial="A"))
        self.assertNotEqual(i18n.tr(msg, "de"), i18n.tr(msg, "cs"))
        self.assertEqual(i18n.tr("Unknown text", "de"), "Unknown text")
        self.assertEqual(i18n.norm("fr"), "en")


if __name__ == "__main__":
    unittest.main()
