"""End-to-end flow against mock HA and mock slicer (no network): upload > slice > ready > print > printing."""
import asyncio
import io
import json
import tempfile
import unittest
from pathlib import Path

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from app.server import create_app
from tests.test_server import make_cfg
from tests.test_threemf import make_3mf

SERIAL = "22E8XX000000001"


def slot_state(n, typ, color, fid, empty=False):
    return {"state": f"{typ} slot", "attributes": {"type": typ, "color": color + "FF", "name": typ,
                                                    "filament_id": fid, "empty": empty, "active": n == 1}}


S = SERIAL.lower()
REGISTRY = {
    "config/device_registry/list": [
        {"id": "device-123", "identifiers": [["bambu_lab", SERIAL]], "via_device_id": None, "name": "P2S"},
        {"id": "ams-1", "identifiers": [["bambu_lab", f"{SERIAL}_AMS_1"]], "via_device_id": "device-123",
         "name": "P2S_AMS_1"}],
    "config/entity_registry/list": [
        {"entity_id": f"sensor.p2s_{S}_print_status", "platform": "bambu_lab", "translation_key": "print_status",
         "device_id": "device-123", "unique_id": f"{SERIAL}_print_status", "disabled_by": None},
        {"entity_id": f"sensor.p2s_{S}_print_progress", "platform": "bambu_lab", "translation_key": "print_progress",
         "device_id": "device-123", "unique_id": f"{SERIAL}_print_progress", "disabled_by": None},
        {"entity_id": f"sensor.p2s_{S}_remaining_time", "platform": "bambu_lab", "translation_key": "remaining_time",
         "device_id": "device-123", "unique_id": f"{SERIAL}_remaining_time", "disabled_by": None},
    ] + [{"entity_id": f"sensor.p2s_{S}_ams_1_tray_{n}", "platform": "bambu_lab", "translation_key": "tray",
          "device_id": "ams-1", "unique_id": f"{SERIAL}_AMS_1_tray_{n}", "disabled_by": None} for n in range(1, 5)],
}


class MockHA:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.states = {
            f"sensor.p2s_{SERIAL.lower()}_print_status": {"state": "idle", "attributes": {}},
            f"sensor.p2s_{SERIAL.lower()}_print_progress": {"state": "0", "attributes": {}},
            f"sensor.p2s_{SERIAL.lower()}_remaining_time": {"state": "0.0", "attributes": {}},
        }
        for n, (typ, col, fid) in enumerate([("PLA", "#FFFFFF", "GFA00"), ("PLA", "#000000", "GFA00"),
                                             ("PETG", "#FF0000", "GFG00"), ("PETG", "#00FF00", "GFG00")], 1):
            self.states[f"sensor.p2s_{SERIAL.lower()}_ams_1_tray_{n}"] = slot_state(n, typ, col, fid)
        self.calls = []
        self.slice_calls = 0
        self.fail_slice = False
        self.busy_after_ensure = False

    def app(self) -> web.Application:
        app = web.Application()
        app.router.add_get("/core/api/states/{e}", self.get_state)
        app.router.add_post("/core/api/template", self.template)
        app.router.add_post("/core/api/bambu_lab/ensure_cache_file", self.ensure)
        app.router.add_post("/core/api/services/{d}/{s}", self.service)
        app.router.add_get("/addons/self/info", self.info)
        app.router.add_get("/health", self.health)
        app.router.add_get("/core/websocket", self.websocket)
        app.router.add_post("/slice", self.slice)
        return app

    async def get_state(self, r):
        st = self.states.get(r.match_info["e"])
        return web.json_response(st) if st else web.Response(status=404)

    async def template(self, r):
        return web.Response(text="device-123")

    async def ensure(self, r):
        data = await r.json()
        f = Path(self.tmp / "media" / "ha-bambulab" / SERIAL / "prints" / "cache" / Path(data["cache_path"]).name)
        assert f.exists() and f.stat().st_size == data["expected_size"]
        assert f.with_suffix(".slice_info.config").exists() or Path(str(f)[:-4] + ".slice_info.config").exists()
        self.calls.append(("ensure", data))
        if self.busy_after_ensure:
            self.states[f"sensor.p2s_{SERIAL.lower()}_print_status"]["state"] = "running"
        return web.json_response({"status": "uploaded"})

    async def service(self, r):
        data = await r.json()
        d, s = r.match_info["d"], r.match_info["s"]
        self.calls.append((f"{d}.{s}", data))
        if (d, s) == ("bambu_lab", "print_project_file"):
            self.states[f"sensor.p2s_{SERIAL.lower()}_print_status"]["state"] = "running"
        return web.json_response([])

    async def info(self, r):
        return web.json_response({"data": {"slug": "local_p2s_tisk"}})

    async def websocket(self, r):
        ws = web.WebSocketResponse()
        await ws.prepare(r)
        await ws.send_json({"type": "auth_required"})
        await ws.receive_json()
        await ws.send_json({"type": "auth_ok"})
        async for msg in ws:
            req = msg.json()
            if req["type"] in REGISTRY:
                res = REGISTRY[req["type"]]
                await ws.send_json({"id": req["id"], "type": "result", "success": True, "result": res})
                continue
            res = [{"id": "admin-1", "is_active": True, "group_ids": ["system-admin"]},
                   {"id": "user-2", "is_active": True, "group_ids": ["system-users"]}]
            await ws.send_json({"id": req["id"], "type": "result", "success": True, "result": res})
        return ws

    async def health(self, r):
        return web.Response(text="ok")

    async def slice(self, r):
        self.slice_calls += 1
        reader = await r.multipart()
        fields = {}
        async for part in reader:
            fields[part.name] = (part.headers.get("Content-Type"), await part.read())
        self.last_slice = fields
        if self.fail_slice:
            return web.Response(status=500, text="boom")
        buf = io.BytesIO()
        make_3mf(buf)
        return web.Response(body=buf.getvalue(), headers={"X-Print-Time-Seconds": "6120", "X-Filament-Used-g": "38.42"})


def job_rev(case, jid):
    from app.server import JOBS
    return case.client.server.app[JOBS].jobs[jid]["_"]["rev"]


class Flow(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmpd = tempfile.TemporaryDirectory()
        self.tmp = Path(self.tmpd.name)
        self.mock = MockHA(self.tmp)
        self.mserver = TestServer(self.mock.app())
        await self.mserver.start_server()
        url = f"http://127.0.0.1:{self.mserver.port}"
        cfg = make_cfg(self.tmp)
        cfg.core_api, cfg.supervisor_api, cfg.slicer_url = f"{url}/core/api", url, url
        cfg.core_ws = f"ws://127.0.0.1:{self.mserver.port}/core/websocket"
        cfg.notify_service = "mobile_app_test"
        self.client = TestClient(TestServer(create_app(cfg)))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        await self.mserver.close()
        self.tmpd.cleanup()

    async def upload(self, name="Držák.3mf", settings=None):
        buf = io.BytesIO()
        make_3mf(buf, settings=settings)
        fd = aiohttp.FormData()
        fd.add_field("file", buf.getvalue(), filename=name, content_type="model/3mf")
        fd.add_field("plate", "1")
        return (await (await self.client.post("/api/jobs", data=fd)).json())["job_id"]

    async def wait_state(self, jid, states, timeout=10):
        for _ in range(int(timeout * 20)):
            job = await (await self.client.get(f"/api/jobs/{jid}")).json()
            if job["state"] in states:
                return job
            await asyncio.sleep(0.05)
        self.fail(f"job stuck in {job['state']}: {job}")

    async def test_full_flow(self):
        jid = await self.upload()
        job = await self.wait_state(jid, ("ready", "error"))
        self.assertEqual(job["state"], "ready", job)
        res = job["result"]
        self.assertEqual(res["time_s"], 6120)
        self.assertEqual(res["weight_g"], 38.42)
        self.assertEqual([f["id"] for f in res["filaments"]], [1, 3])
        self.assertEqual(res["mapping"], [0, -1, 2])      # white PLA to slot 1, red PETG to slot 3
        self.assertEqual(res["blocking"], [])
        self.assertEqual(res["slice_blocking"], [])
        self.assertEqual(job["plates_count"], 1)
        r = await self.client.get(f"/api/jobs/{jid}/preview.png")
        self.assertEqual(await r.read(), b"\x89PNG-one")
        # 3MF as designed: no profile stubs sent
        self.assertNotIn("printerProfile", self.mock.last_slice)
        self.assertEqual(self.mock.last_slice["file"][0], "model/3mf")
        await asyncio.sleep(0.1)
        notes = [c for c in self.mock.calls if c[0] == "notify.mobile_app_test"]
        self.assertEqual(len(notes), 1)
        self.assertIn("1 h 42 min, 38.42 g", notes[0][1]["message"])
        rev = job_rev(self, jid)
        self.assertEqual([a["action"] for a in notes[0][1]["data"]["actions"]], [f"PRINT_{jid}_{rev}", f"CANCEL_{jid}"])
        self.assertEqual(notes[0][1]["data"]["clickAction"], "/local_p2s_tisk")
        self.assertEqual(notes[0][1]["data"]["tag"], f"job_{jid}")

        # bad mapping (PETG filament onto PLA slot) is refused
        r = await self.client.post(f"/api/jobs/{jid}/print", json={"ams_mapping": [0, -1, 0]})
        self.assertEqual(r.status, 409)
        self.assertIn("error", await r.json())

        r = await self.client.post(f"/api/jobs/{jid}/print", json={"ams_mapping": res["mapping"], "timelapse": False, "bed_leveling": True})
        self.assertEqual(r.status, 200, await r.text())
        job = await self.wait_state(jid, ("printing", "error"))
        self.assertEqual(job["state"], "printing", job)
        names = [c[0] for c in self.mock.calls]
        self.assertEqual(names.index("ensure") < names.index("bambu_lab.print_project_file"), True)
        ensure = dict(self.mock.calls[names.index("ensure")][1])
        self.assertEqual(ensure["serial"], SERIAL)
        self.assertTrue(ensure["cache_path"].startswith(f"{SERIAL}/prints/cache/p2st-{jid}-drzak"), ensure)
        call = self.mock.calls[names.index("bambu_lab.print_project_file")][1]
        self.assertEqual(call["device_id"], "device-123")
        self.assertEqual(call["filepath"], f"cache/p2st-{jid}-drzak.gcode.3mf")
        self.assertEqual(call["ams_mapping"], "0,-1,2")
        self.assertEqual((call["plate"], call["timelapse"], call["bed_leveling"], call["flow_cali"],
                          call["vibration_cali"], call["layer_inspect"], call["use_ams"]),
                         (1, False, True, False, False, True, True))
        cache = self.tmp / "media/ha-bambulab" / SERIAL / "prints/cache"
        stem = f"p2st-{jid}-drzak.gcode"
        for suffix in (".3mf", ".slice_info.config", ".png"):
            self.assertTrue((cache / (stem + suffix)).exists(), suffix)
        # second print attempt is refused (idempotence / busy)
        r = await self.client.post(f"/api/jobs/{jid}/print", json={})
        self.assertEqual(r.status, 409)
        st = await (await self.client.get("/api/status")).json()
        self.assertTrue(st["busy"])
        self.assertEqual(st["printer"]["state"], "running")
        self.assertEqual(len(st["slots"]), 4)
        self.assertEqual(st["slots"][2]["color"], "#FF0000")
        # cannot cancel or delete a printing job
        self.assertEqual((await self.client.post(f"/api/jobs/{jid}/cancel")).status, 409)
        self.assertEqual((await self.client.delete(f"/api/jobs/{jid}")).status, 409)

    async def test_printer_busy_refused(self):
        jid = await self.upload()
        await self.wait_state(jid, ("ready",))
        self.mock.states[f"sensor.p2s_{SERIAL.lower()}_print_status"]["state"] = "running"
        r = await self.client.post(f"/api/jobs/{jid}/print", json={})
        self.assertEqual(r.status, 409)
        job = await (await self.client.get(f"/api/jobs/{jid}")).json()
        self.assertEqual(job["state"], "ready")
        self.assertFalse(any(c[0] == "ensure" for c in self.mock.calls))

    async def test_slicer_error(self):
        self.mock.fail_slice = True
        jid = await self.upload()
        job = await self.wait_state(jid, ("error",))
        self.assertIn("Slicování selhalo", job["error"])
        self.assertEqual((await self.client.delete(f"/api/jobs/{jid}")).status, 200)
        self.assertEqual((await self.client.get(f"/api/jobs/{jid}")).status, 404)

    async def test_stl_uses_stubs(self):
        fd = aiohttp.FormData()
        fd.add_field("file", b"solid x", filename="kostka.stl", content_type="model/stl")
        jid = (await (await self.client.post("/api/jobs", data=fd)).json())["job_id"]
        await self.wait_state(jid, ("ready", "error"))
        f = self.mock.last_slice
        self.assertEqual(f["file"][0], "model/stl")
        self.assertEqual(f["arrange"][1], b"1")
        self.assertEqual(json.loads(f["printerProfile"][1])["name"], "Bambu Lab P2S 0.4 nozzle")
        self.assertEqual(json.loads(f["presetProfile"][1])["name"], "0.20mm Standard @BBL P2S")
        self.assertEqual(json.loads(f["filamentProfile"][1])["name"], "Generic PLA @BBL P2S")

    async def test_foreign_3mf_is_resliced_with_stubs(self):
        proj = {"printer_model": "Bambu Lab X1 Carbon", "layer_height": "0.2", "wall_loops": "3",
                "sparse_infill_density": "15%", "outer_wall_speed": ["200"],
                "filament_type": ["PLA", "PETG"], "filament_colour": ["#FF0000", "#00FF00"]}
        jid = await self.upload(settings=proj)
        job = await self.wait_state(jid, ("ready", "error"))
        self.assertEqual(job["state"], "ready", job)
        f = self.mock.last_slice
        self.assertEqual(f["file"][0], "model/3mf")
        self.assertNotIn("arrange", f)
        self.assertEqual(json.loads(f["printerProfile"][1])["name"], "Bambu Lab P2S 0.4 nozzle")
        proc = json.loads(f["presetProfile"][1])
        self.assertEqual((proc["name"], proc["wall_loops"], proc["sparse_infill_density"]),
                         ("0.20mm Standard @BBL P2S", "3", "15%"))
        self.assertNotIn("outer_wall_speed", proc)
        self.assertTrue(any("přeslicováno pro P2S" in w and "Bambu Lab X1 Carbon" in w
                            for w in job["result"]["warnings"]), job["result"]["warnings"])

    async def test_cancel_ready_and_reslice(self):
        jid = await self.upload()
        await self.wait_state(jid, ("ready",))
        r = await self.client.post(f"/api/jobs/{jid}/slice", json={"plate": 1})
        self.assertEqual(r.status, 200)
        await self.wait_state(jid, ("ready",))
        self.assertEqual(self.mock.slice_calls, 2)
        r = await self.client.post(f"/api/jobs/{jid}/cancel")
        self.assertEqual(r.status, 200)
        job = await (await self.client.get(f"/api/jobs/{jid}")).json()
        self.assertEqual(job["state"], "cancelled")
        r = await self.client.post(f"/api/jobs/{jid}/print", json={})
        self.assertEqual(r.status, 409)

    async def test_delete_queued_and_stop_keeps_jobs(self):
        from app.server import JOBS
        jobs = self.client.server.app[JOBS]
        await jobs.sem.acquire()               # a foreign slice occupies the semaphore
        try:
            jid = await self.upload()
            await asyncio.sleep(0.2)
            self.assertEqual(jobs.jobs[jid]["state"], "queued")
            self.assertEqual((await self.client.delete(f"/api/jobs/{jid}")).status, 200)
            await asyncio.sleep(0.1)
            self.assertNotIn(jid, jobs.jobs)
            self.assertNotIn(jid, [j["id"] for j in jobs.store.load_all()])
            jid2 = await self.upload()
            await asyncio.sleep(0.2)
            await jobs.stop()                   # shutdown must keep the job resumable
            self.assertEqual(jobs.jobs[jid2]["state"], "queued")
            self.assertEqual([j["state"] for j in jobs.store.load_all() if j["id"] == jid2], ["queued"])
        finally:
            jobs.sem.release()

    async def test_printer_busy_after_upload(self):
        self.mock.busy_after_ensure = True  # a print starts elsewhere while the upload runs
        jid = await self.upload()
        await self.wait_state(jid, ("ready",))
        await self.client.post(f"/api/jobs/{jid}/print", json={})
        job = await self.wait_state(jid, ("error", "printing"))
        self.assertEqual(job["state"], "error")
        self.assertIn("mezitím", job["error"])
        self.assertFalse(any(c[0] == "bambu_lab.print_project_file" for c in self.mock.calls))


if __name__ == "__main__":
    unittest.main()


def ev(action, user="admin-1", data=None, etype="mobile_app_notification_action"):
    e = {"event_type": etype, "data": data if data is not None else {"action": action}}
    if user:
        e["context"] = {"user_id": user}
    return e


class Events(Flow):
    """Notification actions and share events go through the same checks as the UI."""

    async def handlers(self):
        from app.notify import EventHandlers, Notifier
        from app.server import HAK, JOBS, MW
        app = self.client.server.app
        notifier = Notifier(app[JOBS].cfg, app[HAK])
        return EventHandlers(app[JOBS], app[MW], notifier), app

    async def test_print_action(self):
        jid = await self.upload()
        await self.wait_state(jid, ("ready",))
        h, _ = await self.handlers()
        await h.handle(ev("PRINT_deadbeef"))  # unknown job
        self.assertFalse(any(c[0] == "ensure" for c in self.mock.calls))
        await h.handle(ev(f"PRINT_{jid}_{job_rev(self, jid)}"))
        job = await self.wait_state(jid, ("printing", "error"))
        self.assertEqual(job["state"], "printing")
        call = next(c[1] for c in self.mock.calls if c[0] == "bambu_lab.print_project_file")
        self.assertEqual(call["ams_mapping"], "0,-1,2")

    async def test_cancel_action_and_busy_printer(self):
        jid = await self.upload()
        await self.wait_state(jid, ("ready",))
        h, _ = await self.handlers()
        self.mock.states[f"sensor.p2s_{SERIAL.lower()}_print_status"]["state"] = "running"
        await h.handle(ev(f"PRINT_{jid}_{job_rev(self, jid)}"))
        job = await (await self.client.get(f"/api/jobs/{jid}")).json()
        self.assertEqual(job["state"], "ready")
        await asyncio.sleep(0.1)
        self.assertTrue(any("není volná" in c[1]["message"] for c in self.mock.calls if c[0].startswith("notify.")))
        await h.handle(ev(f"CANCEL_{jid}"))
        job = await (await self.client.get(f"/api/jobs/{jid}")).json()
        self.assertEqual(job["state"], "cancelled")

    async def test_foreign_sender_and_stale_rev(self):
        jid = await self.upload()
        await self.wait_state(jid, ("ready",))
        h, _ = await self.handlers()
        rev = job_rev(self, jid)
        for user in (None, "user-2", "nobody"):  # no context, non-admin, unknown
            await h.handle(ev(f"PRINT_{jid}_{rev}", user))
        await h.handle(ev(f"CANCEL_{jid}", "user-2"))
        job = await (await self.client.get(f"/api/jobs/{jid}")).json()
        self.assertEqual(job["state"], "ready")
        self.assertFalse(any(c[0] == "ensure" for c in self.mock.calls))
        await h.handle(ev(f"PRINT_{jid}_0000"))   # stale revision
        await h.handle(ev(f"PRINT_{jid}"))        # old-style action without revision
        await asyncio.sleep(0.1)
        self.assertEqual((await (await self.client.get(f"/api/jobs/{jid}")).json())["state"], "ready")
        self.assertTrue(any("mezitím změnil" in c[1]["message"] for c in self.mock.calls if c[0].startswith("notify.")))
        h.allowed_user_id = "user-2"   # explicit option wins over the admin rule
        await h.handle(ev(f"CANCEL_{jid}", "admin-1"))
        self.assertEqual((await (await self.client.get(f"/api/jobs/{jid}")).json())["state"], "ready")
        await h.handle(ev(f"CANCEL_{jid}", "user-2"))
        self.assertEqual((await (await self.client.get(f"/api/jobs/{jid}")).json())["state"], "cancelled")

    async def test_share(self):
        h, _ = await self.handlers()
        await h.handle(ev(None, data={"text": "žádný odkaz"}, etype="mobile_app.share"))
        await h.handle(ev(None, data={"url": "https://example.com/models/1"}, etype="mobile_app.share"))
        await asyncio.sleep(0.1)
        self.assertFalse(any(c[0].startswith("notify.") for c in self.mock.calls))
        await h.handle(ev(None, data={"subject": "Model", "text": "Koukni https://makerworld.com/en/models/321-x#profileId-5"},
                          etype="mobile_app.share"))
        await asyncio.sleep(0.1)
        notes = [c[1]["message"] for c in self.mock.calls if c[0].startswith("notify.")]
        self.assertEqual(len(notes), 1)
        self.assertIn("nepodařilo", notes[0])   # not logged in
        self.assertEqual((await (await self.client.get("/api/jobs")).json())["jobs"], [])
