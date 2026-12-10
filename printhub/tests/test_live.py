import asyncio
import unittest
from pathlib import Path
from types import SimpleNamespace

from app.ha_api import HAError
from app.live import ACCENT_HEX, Live, bar_color, live_payload, render_card

RUN = {"state": "running", "progress": 48.4, "remaining_h": 1.1, "end": "2026-12-08T20:55:00+00:00",
       "job": "Držák", "cover": "x", "layer": 120, "layers": 250}


class FakeHA:
    def __init__(self):
        self.calls, self.fail = [], False
        self.posts, self.post_fail = [], False

    async def call_service(self, domain, service, data):
        if self.fail:
            raise HAError("502")
        self.calls.append(data)

    async def get_state(self, entity_id):
        return None

    async def post(self, path, data, timeout=20):
        if self.post_fail:
            raise HAError("502")
        self.posts.append((path, data))


class FakePrinter:
    def __init__(self):
        self.info_ = {"state": "idle"}

    async def info(self):
        return self.info_

    async def slots(self):
        return []

    async def image_entity(self, kind):
        if kind == "camera":
            return "camera.p2s", "camera_proxy"
        return "image.cover", "image_proxy"


def make():
    ha, pr = FakeHA(), FakePrinter()
    notifier = SimpleNamespace(_click_path=lambda: asyncio.sleep(0, "/p"))
    live = Live(SimpleNamespace(notify_service="x"), ha, pr, notifier, Path("/nonexistent"))

    async def card(info):
        pass
    live._card = card

    async def step(info):
        pr.info_ = info
        await live.tick()
    return ha, live, step


class TestLive(unittest.TestCase):
    def test_payload_keeps_promotion(self):
        p = live_payload(RUN, "/api/image_proxy/x", "/p")
        d = p["data"]
        self.assertTrue(d["live_update"])
        self.assertEqual((d["progress"], d["progress_max"], d["when"]), (48, 100, 1796763300))
        self.assertTrue(d["chronometer"])
        self.assertTrue(p["title"].endswith(" · \u2060"))  # gap before the countdown Android draws after the title
        self.assertNotIn("zbývá", p["message"])  # the countdown shows it
        for bad in ("image", "persistent", "group"):  # each one cancels the Live Update promotion
            self.assertNotIn(bad, d)
        self.assertIn("vrstva 120/250", p["message"])

    def test_bar_color(self):
        slot = lambda c, active=True: {"color": c, "active": active, "empty": False}
        self.assertEqual(bar_color([slot("#F98C36")]), "#F98C36")
        self.assertEqual(bar_color([slot("#FFFFFF")]), ACCENT_HEX)  # white bar would vanish
        self.assertEqual(bar_color([slot("#1A1A1A")]), ACCENT_HEX)
        self.assertEqual(bar_color([slot("#F98C36", False)]), ACCENT_HEX)
        self.assertEqual(bar_color(None), ACCENT_HEX)
        d = live_payload(dict(RUN, slots=[slot("#E03C31")]), "", "/p")["data"]
        self.assertEqual(d["progress_segments"], [{"length": 100, "color": "#E03C31"}])

    def test_paused_has_no_countdown(self):
        d = live_payload(dict(RUN, state="pause"), "", "/p")["data"]
        self.assertNotIn("chronometer", d)
        self.assertNotIn("icon_url", d)

    def test_transitions(self):
        ha, live, step = make()

        async def go():
            await step({"state": "idle"})                 # after restart: clear a possible leftover once
            await step({"state": "idle"})                 # nothing
            await step(dict(RUN, state="prepare"))        # live, 0 %
            await step(RUN)                               # live
            await step(dict(RUN, progress=48.9))          # same percent: nothing
            await step({"state": "unknown"})              # MQTT blip: ignored
            await step(dict(RUN, progress=60))            # +5 % but under 3 min: nothing
            live._sent_at -= 200
            await step(dict(RUN, progress=52))            # under 5 %: nothing
            await step(dict(RUN, progress=60))            # update
            await step(dict(RUN, state="finish"))         # clear + done
            await step({"state": "idle"})                 # nothing
        asyncio.run(go())
        msgs = [c["message"] for c in ha.calls]
        self.assertEqual(msgs[0], "clear_notification")
        self.assertEqual(len(msgs), 6, msgs)
        self.assertIn("0 %", msgs[1])
        self.assertEqual(msgs[4:], ["clear_notification", "Tisk je hotový"])
        self.assertEqual(ha.calls[5]["data"]["image"], "/api/camera_proxy/camera.p2s")  # last camera frame, not the cover

    def test_failed_clear_is_retried(self):
        ha, live, step = make()

        async def go():
            await step(RUN)
            ha.fail = True
            await step(dict(RUN, state="finish"))
            ha.fail = False
            await step(dict(RUN, state="finish"))
        asyncio.run(go())
        self.assertEqual([c["message"] for c in ha.calls][1:], ["clear_notification", "Tisk je hotový"])

    def test_card_renders(self):
        png = render_card(RUN, [{"color": "#FF0000", "type": "PLA", "empty": False, "active": True}], "20", b"")
        self.assertTrue(png.startswith(b"\x89PNG"))
        self.assertTrue(render_card({"state": "idle"}, [], None, b"not an image").startswith(b"\x89PNG"))

    def test_card_with_camera(self):
        import io
        from PIL import Image
        jpg = io.BytesIO()
        Image.new("RGB", (192, 108), (120, 120, 120)).save(jpg, "JPEG")
        dark = io.BytesIO()
        Image.new("RGB", (192, 108), (3, 3, 3)).save(dark, "JPEG")
        lit = render_card(RUN, [], "20", b"", jpg.getvalue(), "19:58")
        off = render_card(RUN, [], "20", b"", dark.getvalue(), "19:58")
        plate = render_card(RUN, [], "20", b"")
        self.assertNotEqual(lit, plate)
        self.assertEqual(off, plate)  # chamber light off: no black square, the plate instead


if __name__ == "__main__":
    unittest.main()
