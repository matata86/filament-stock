"""Print files already on the printer (ha-bambulab cache): list, thumbnail proxy, pre-sliced job, print without staging."""
import asyncio
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from app import threemf
from app.printer import cache_filename, display_name
from app.server import create_app
from tests.test_flow import SERIAL, MockHA
from tests.test_server import make_cfg
from tests.test_threemf import make_3mf

NAME = "537447-Držák (v2).gcode.3mf"
PATH = f"{SERIAL}/prints/cache/{NAME}"
THUMB = f"{SERIAL}/prints/cache/537447-Držák (v2).gcode.png"


class Names(unittest.TestCase):
    def test_display_name(self):
        self.assertEqual(display_name("537447-tuya_vertikal_magnet01.gcode.3mf"), "tuya_vertikal_magnet01")
        self.assertEqual(display_name("model.3MF"), "model")
        self.assertEqual(display_name("p2st-ab12-drzak.gcode.3mf"), "p2st-ab12-drzak")
        self.assertEqual(display_name("123-.gcode.3mf"), "123-.gcode.3mf")  # nothing left: keep the file name

    def test_cache_path_validation(self):
        ok = f"{SERIAL}/prints/cache/537447-a b (1).gcode.3mf"
        self.assertEqual(cache_filename(ok, SERIAL), "537447-a b (1).gcode.3mf")
        for bad in ("", f"{SERIAL}/prints/cache/", f"{SERIAL}/prints/cache/../../secret.png", f"{SERIAL}/prints/cache/..",
                    f"{SERIAL}/prints/cache/sub/a.3mf", f"OTHER/prints/cache/a.3mf", f"{SERIAL}/prints/a.3mf",
                    f"/{SERIAL}/prints/cache/a.3mf", f"{SERIAL}/prints/cache/a\\b.3mf", f"{SERIAL}/prints/cache/a\n.3mf"):
            self.assertIsNone(cache_filename(bad, SERIAL), bad)

    def test_sliced_plates(self):
        buf = io.BytesIO()
        make_3mf(buf)
        self.assertEqual(threemf.sliced_plates(buf), [1])
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as zf:
            zf.writestr("Metadata/plate_2.gcode", "G28")
            zf.writestr("Metadata/plate_1.png", b"x")
        self.assertEqual(threemf.sliced_plates(raw), [2])
        self.assertEqual(threemf.sliced_plates(io.BytesIO(b"not a zip")), [])


class PrinterMock(MockHA):
    def __init__(self, tmp):
        super().__init__(tmp)
        buf = io.BytesIO()
        make_3mf(buf)
        self.files = {PATH: buf.getvalue(), THUMB: b"\x89PNG-thumb"}
        self.fetched = []

    def app(self) -> web.Application:
        app = super().app()
        app.router.add_get("/core/api/bambu_lab/print_history", self.history)
        app.router.add_get("/core/api/bambu_lab/file_cache/{p:.+}", self.file_cache)
        return app

    async def history(self, r):
        return web.json_response({"files": [
            {"filename": NAME, "path": PATH, "type": "prints", "size": len(self.files[PATH]),
             "modified": "2026-12-10T16:13:14.388668", "thumbnail_path": THUMB},
            {"filename": "5-b.gcode.3mf", "path": f"{SERIAL}/prints/cache/5-b.gcode.3mf", "type": "prints", "size": 5,
             "modified": "2026-12-09T10:00:00", "thumbnail_path": None},
            {"filename": "x.png", "path": f"{SERIAL}/prints/cache/x.png", "type": "prints", "size": 1, "modified": "2026-12-08T10:00:00"},
            {"filename": "evil.3mf", "path": f"{SERIAL}/prints/cache/../evil.3mf", "type": "prints", "size": 1, "modified": "2026-12-07T10:00:00"},
        ]})

    async def file_cache(self, r):
        p = r.match_info["p"]
        self.fetched.append(p)
        data = self.files.get(p)
        if data is None:
            return web.Response(status=404)
        return web.Response(body=data, content_type="image/png" if p.endswith(".png") else "application/octet-stream")

    async def ensure(self, r):  # the file is already in the cache, nothing is staged
        self.calls.append(("ensure", await r.json()))
        return web.json_response({"status": "present"})


class PrinterFiles(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmpd = tempfile.TemporaryDirectory()
        self.tmp = Path(self.tmpd.name)
        self.mock = PrinterMock(self.tmp)
        self.mserver = TestServer(self.mock.app())
        await self.mserver.start_server()
        url = f"http://127.0.0.1:{self.mserver.port}"
        cfg = make_cfg(self.tmp)
        cfg.core_api, cfg.supervisor_api, cfg.slicer_url = f"{url}/core/api", url, url
        cfg.core_ws = f"ws://127.0.0.1:{self.mserver.port}/core/websocket"
        self.client = TestClient(TestServer(create_app(cfg)))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        await self.mserver.close()
        self.tmpd.cleanup()

    async def wait_state(self, jid, states):
        for _ in range(200):
            job = await (await self.client.get(f"/api/jobs/{jid}")).json()
            if job["state"] in states:
                return job
            await asyncio.sleep(0.05)
        self.fail(f"job stuck: {job}")

    async def test_list_and_thumbnail(self):
        files = (await (await self.client.get("/api/printer/files")).json())["files"]
        self.assertEqual([f["name"] for f in files], ["Držák (v2)", "b"])  # only .3mf files of the cache, no traversal
        self.assertEqual((files[0]["path"], files[0]["thumb"], files[1]["thumb"]), (PATH, THUMB, None))
        r = await self.client.get("/api/printer/file_thumb", params={"path": THUMB})
        self.assertEqual((r.status, r.content_type, await r.read()), (200, "image/png", b"\x89PNG-thumb"))
        self.assertEqual(self.mock.fetched, [THUMB])
        for bad in (f"{SERIAL}/prints/cache/../../x.png", f"OTHER/prints/cache/x.png", ""):
            self.assertEqual((await self.client.get("/api/printer/file_thumb", params={"path": bad})).status, 400, bad)
        self.assertEqual((await self.client.get("/api/printer/file_thumb", params={"path": PATH})).status, 404)  # not an image
        self.assertEqual(self.mock.fetched, [THUMB, PATH])  # nothing else reached HA

    async def test_presliced_job_skips_slicer_and_prints_from_cache(self):
        r = await self.client.post("/api/jobs", json={"printer_file": PATH})
        jid = (await r.json())["job_id"]
        job = await self.wait_state(jid, ("ready", "error"))
        self.assertEqual(job["state"], "ready", job)
        self.assertEqual((job["title"], job["source"], job["plate"]), ("Držák (v2)", "printer", 1))
        self.assertEqual(job["result"]["time_s"], 6120)
        self.assertEqual(job["result"]["mapping"], [0, -1, 2])
        self.assertEqual(self.mock.slice_calls, 0)
        self.assertEqual((await self.client.get(f"/api/jobs/{jid}/preview.png")).status, 200)

        r = await self.client.post(f"/api/jobs/{jid}/print", json={})
        self.assertEqual(r.status, 200, await r.text())
        job = await self.wait_state(jid, ("printing", "error"))
        self.assertEqual(job["state"], "printing", job)
        ensure = next(c[1] for c in self.mock.calls if c[0] == "ensure")
        self.assertEqual((ensure["cache_path"], ensure["expected_size"]), (PATH, len(self.mock.files[PATH])))
        start = next(c[1] for c in self.mock.calls if c[0] == "bambu_lab.print_project_file")
        self.assertEqual((start["filepath"], start["plate"]), (f"cache/{NAME}", 1))
        # nothing was staged into the cache under a p2st- name
        self.assertFalse(list((self.tmp / "media/ha-bambulab" / SERIAL / "prints/cache").glob("p2st-*")))

    async def test_unsliced_file_falls_back_to_slicer(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf, zipfile.ZipFile(io.BytesIO(self.mock.files[PATH])) as src:
            for n in src.namelist():
                if not n.endswith(".gcode"):
                    zf.writestr(n, src.read(n))
        self.mock.files[PATH] = buf.getvalue()
        jid = (await (await self.client.post("/api/jobs", json={"printer_file": PATH})).json())["job_id"]
        job = await self.wait_state(jid, ("ready", "error"))
        self.assertEqual(job["state"], "ready", job)
        self.assertEqual(self.mock.slice_calls, 1)

    async def test_invalid_path_refused(self):
        for bad in (f"{SERIAL}/prints/cache/../x.3mf", f"OTHER/prints/cache/{NAME}", f"{SERIAL}/prints/cache/x.png"):
            r = await self.client.post("/api/jobs", json={"printer_file": bad})
            self.assertEqual(r.status, 400, bad)
        self.assertEqual((await (await self.client.get("/api/jobs")).json())["jobs"], [])


if __name__ == "__main__":
    unittest.main()
