import unittest

from app import ams
from app.entities import PrinterEntities


def slot(n, typ="PLA", color="#FFFFFF", fid="GFA00", empty=False):
    return {"slot": n, "type": typ, "color": color, "name": "", "filament_id": fid, "empty": empty, "active": False}


def fil(i, typ="PLA", color="#FFFFFF", used=10.0, idx=""):
    return {"id": i, "type": typ, "color": color, "used_g": used, "tray_info_idx": idx}


class Mapping(unittest.TestCase):
    def test_score(self):
        s = slot(1, "PLA", "#FFFFFF", "GFA00")
        self.assertEqual(ams.score(fil(1, "PLA", "#FFFFFF", idx="GFA00"), s), 111)
        self.assertEqual(ams.score(fil(1, "PLA", "#000000"), s), 10)
        self.assertEqual(ams.score(fil(1, "PETG", "#FFFFFF"), s), 1)
        self.assertEqual(ams.score(fil(1, "PETG", "#000000"), s), 0)
        self.assertEqual(ams.score(fil(1, "PLA-CF"), s), 11)

    def test_auto_by_tray_idx_and_type(self):
        slots = [slot(1, "PLA", "#FFFFFF", "GFA00"), slot(2, "PETG", "#FF0000", "GFG00"),
                 slot(3, "PLA", "#000000", "GFA00"), slot(4, empty=True)]
        fils = [fil(1, "PETG", "#FF0000", idx="GFG00"), fil(3, "PLA", "#000000", idx="GFA00")]
        mapping, blocking = ams.auto_mapping(fils, slots)
        self.assertEqual(mapping, [1, -1, 2])
        self.assertEqual(blocking, [])

    def test_empty_slots_excluded(self):
        slots = [slot(1, empty=True), slot(2, "PLA", "#112233"), slot(3, empty=True), slot(4, empty=True)]
        mapping, blocking = ams.auto_mapping([fil(1, "PLA", "#FFFFFF")], slots)
        self.assertEqual(mapping, [1])
        self.assertEqual(blocking, [])

    def test_unique_slots_preferred(self):
        slots = [slot(1, "PLA", "#FFFFFF"), slot(2, "PLA", "#FFFFFF")]
        mapping, _ = ams.auto_mapping([fil(1, used=20), fil(2, used=10)], slots)
        self.assertEqual(sorted(mapping), [0, 1])

    def test_type_mismatch_blocks(self):
        slots = [slot(1, "PLA"), slot(2, empty=True), slot(3, empty=True), slot(4, empty=True)]
        mapping, blocking = ams.auto_mapping([fil(1, "PETG")], slots)
        self.assertEqual(mapping, [0])
        self.assertEqual(len(blocking), 1)
        self.assertIn("PETG", blocking[0])

    def test_all_empty_blocks(self):
        mapping, blocking = ams.auto_mapping([fil(2)], [slot(n, empty=True) for n in range(1, 5)])
        self.assertEqual(mapping, [-1, -1])
        self.assertTrue(blocking)

    def test_validate(self):
        slots = [slot(1, "PLA"), slot(2, "PETG"), slot(3, empty=True), slot(4, "PLA")]
        fils = [fil(1, "PLA"), fil(2, "PETG")]
        self.assertEqual(ams.validate_mapping([0, 1], fils, slots), [])
        self.assertTrue(ams.validate_mapping([0], fils, slots))          # wrong length
        self.assertTrue(ams.validate_mapping([0, 2], fils, slots))       # empty slot
        self.assertTrue(ams.validate_mapping([1, 0], fils, slots))       # type mismatch
        self.assertTrue(ams.validate_mapping([0, 7], fils, slots))       # out of range
        self.assertTrue(ams.validate_mapping([0, -1], fils, slots))      # used filament unmapped
        self.assertTrue(ams.validate_mapping("0,1", fils, slots))


class FakeHA:
    def __init__(self, states):
        self.states = states

    async def get_state(self, entity):
        return self.states.get(entity)


PE = PrinterEntities(serial="X", device_id="d", trays=[f"sensor.p2s_x_ams_1_tray_{n}" for n in range(1, 5)],
                     stock=[f"sensor.filament_p2s_x_ams_1_tray_{n}" for n in range(1, 4)] + [""])


class LoadSlots(unittest.IsolatedAsyncioTestCase):
    async def test_name_from_slot_remaining_from_tray(self):
        st = {f"sensor.p2s_x_ams_1_tray_{n}": {"state": "x", "attributes": {"type": "PLA", "name": "Bambu PLA Basic"}}
              for n in range(1, 5)}
        st["sensor.filament_p2s_x_ams_1_tray_1"] = {"state": "248.64", "attributes": {}}
        st["sensor.filament_p2s_x_ams_1_tray_2"] = {"state": "unknown", "attributes": {}}
        slots = await ams.load_slots(FakeHA(st), PE)
        self.assertEqual((slots[0]["name"], slots[0]["remaining_g"]), ("Bambu PLA Basic", 248.6))
        self.assertIsNone(slots[1]["remaining_g"])  # not a number
        self.assertIsNone(slots[2]["remaining_g"])  # no tray state
        self.assertIsNone(slots[3]["remaining_g"])  # no Filament Stock entity
        self.assertEqual(slots[2]["name"], "Bambu PLA Basic")


if __name__ == "__main__":
    unittest.main()
