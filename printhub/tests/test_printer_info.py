import asyncio
import unittest

from app.ha_api import HAError
from app.entities import PrinterEntities
from app.printer import Printer


PE = PrinterEntities(serial="ABC", device_id="dev", name="P2S", ents={
    "sensor.print_status": "sensor.printer_abc_print_status", "sensor.print_progress": "sensor.printer_abc_print_progress",
    "sensor.subtask_name": "sensor.p2s_abc_task_name", "sensor.nozzle_temp": "sensor.p2s_abc_nozzle_temperature",
    "sensor.end_time": "sensor.p2s_abc_end_time", "sensor.bed_temp": "sensor.p2s_abc_bed_temperature",
    "image.cover_image": "image.p2s_abc_cover_image"}, ams={"humidity": "sensor.p2s_abc_ams_1_humidity"})


def printer(ha):
    p = Printer(None, ha)
    p.entities = lambda: asyncio.sleep(0, PE)
    return p


class FakeHA:
    def __init__(self, states, down=False):
        self.states, self.down = states, down

    async def get_state(self, ent):
        if self.down:
            raise HAError("down")
        if ent not in self.states:
            raise HAError("missing")
        return {"state": self.states[ent]}


class PrinterInfoTest(unittest.TestCase):
    def test_fields(self):
        ha = FakeHA({
            "sensor.printer_abc_print_status": "RUNNING", "sensor.printer_abc_print_progress": "42",
            "sensor.p2s_abc_task_name": "kostka", "sensor.p2s_abc_nozzle_temperature": "219.5",
            "sensor.p2s_abc_end_time": "unknown", "image.p2s_abc_cover_image": "2026-12-08T20:00:00", "sensor.p2s_abc_ams_1_humidity": "18",
        })
        out = asyncio.run(printer(ha).info())
        self.assertEqual(out["state"], "running")
        self.assertEqual(out["progress"], 42.0)
        self.assertEqual(out["nozzle"], 219.5)
        self.assertEqual(out["job"], "kostka")
        self.assertIsNone(out["end"])          # unknown text -> None
        self.assertIsNone(out["bed"])          # missing sensor does not break the rest
        self.assertEqual(out["cover"], "2026-12-08T20:00:00")
        self.assertEqual((out["humidity"], out["name"]), (18.0, "P2S"))
        self.assertIsNone(out["chamber"])      # no entity for it: not queried

    def test_unavailable(self):
        out = asyncio.run(printer(FakeHA({}, down=True)).info())
        self.assertEqual(out["state"], "unavailable")


if __name__ == "__main__":
    unittest.main()
