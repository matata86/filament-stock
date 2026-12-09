"""Offline smoke tests: ingress filter, static files, API errors (no network, no HA)."""
import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from app import settings, thumbs
from app.server import create_app


def make_cfg(tmp: Path, sources="127.0.0.1") -> settings.Settings:
    web = tmp / "web"
    web.mkdir()
    (web / "index.html").write_text("<h1>ok</h1>")
    (web / "app.js").write_text("//js")
    cfg = settings.load()
    cfg.data_dir, cfg.media_dir, cfg.web_dir = tmp / "data", tmp / "media", web
    cfg.allowed_sources = frozenset(sources.split(","))
    cfg.supervisor_token = ""
    cfg.core_api = "http://127.0.0.1:9/core/api"  # nothing listens here
    return cfg


class ServerSmoke(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)  # registered first, so it runs after the client is closed

    async def client(self, sources="127.0.0.1"):
        c = TestClient(TestServer(create_app(make_cfg(Path(self.tmp.name), sources))))
        await c.start_server()
        self.addAsyncCleanup(c.close)
        return c

    async def test_static(self):
        c = await self.client()
        r = await c.get("/")
        self.assertEqual(r.status, 200)
        self.assertIn("ok", await r.text())
        self.assertEqual((await c.get("/app.js")).status, 200)

    async def test_foreign_source_forbidden(self):
        c = await self.client(sources="172.30.32.2")
        for path in ("/", "/api/status", "/app.js"):
            self.assertEqual((await c.get(path)).status, 403, path)

    async def test_api_errors_are_json(self):
        c = await self.client()
        r = await c.get("/api/jobs/nope")
        self.assertEqual(r.status, 404)
        self.assertIn("error", await r.json())
        r = await c.get("/thumb?u=https://evil.com/a.png")
        self.assertEqual(r.status, 403)
        self.assertIn("error", await r.json())
        r = await c.post("/api/auth/send_code", json={"email": "bad"})
        self.assertEqual(r.status, 400)
        r = await c.post("/api/jobs", json={"design_id": 1})
        self.assertEqual(r.status, 401)
        r = await c.post("/api/mw/resolve", json={"url": "https://example.com/x"})
        self.assertEqual(r.status, 400)

    async def test_status_degrades_without_ha(self):
        c = await self.client()
        r = await c.get("/api/status")
        self.assertEqual(r.status, 200)
        data = await r.json()
        self.assertEqual(data["printer"]["state"], "unavailable")
        self.assertFalse(data["auth"]["logged_in"])
        self.assertEqual(data["defaults"], {"timelapse": False, "bed_leveling": True})
        self.assertFalse(data["busy"])

    async def test_upload_creates_job(self):
        c = await self.client()
        import aiohttp
        fd = aiohttp.FormData()
        fd.add_field("file", b"not a stl", filename="kostka.stl", content_type="model/stl")
        fd.add_field("plate", "1")
        r = await c.post("/api/jobs", data=fd)
        self.assertEqual(r.status, 200)
        jid = (await r.json())["job_id"]
        r = await c.get(f"/api/jobs/{jid}")
        job = await r.json()
        self.assertEqual(job["title"], "kostka")
        self.assertNotIn("_", job)
        fd = aiohttp.FormData()
        fd.add_field("file", b"x", filename="a.exe")
        self.assertEqual((await c.post("/api/jobs", data=fd)).status, 400)
        listing = await (await c.get("/api/jobs")).json()
        self.assertEqual(len(listing["jobs"]), 1)


class ThumbWhitelist(unittest.IsolatedAsyncioTestCase):
    async def test_denied_before_any_request(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(thumbs.ThumbError) as cm:
                await thumbs.fetch(None, Path(d), "https://evil.example/x.png")
            self.assertEqual(cm.exception.status, 403)
            with self.assertRaises(thumbs.ThumbError):
                await thumbs.fetch(None, Path(d), "http://makerworld.bblmw.com/x.png")

    async def test_large_body_complete_and_svg_refused(self):
        import aiohttp
        from unittest import mock
        from aiohttp import web
        big = b"\x89PNG" + b"x" * 300_000

        async def png(r):
            return web.Response(body=big, content_type="image/png")

        async def svg(r):
            return web.Response(body=b"<svg onload='x'/>", content_type="image/svg+xml")

        async def huge(r):
            return web.Response(body=b"0" * (thumbs.MAX_BYTES + 1), content_type="image/png")
        app = web.Application()
        app.router.add_get("/png", png)
        app.router.add_get("/svg", svg)
        app.router.add_get("/huge", huge)
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        async with TestServer(app) as srv, aiohttp.ClientSession() as session:
            base = f"http://127.0.0.1:{srv.port}"
            with mock.patch.object(thumbs, "host_allowed", lambda u: True):
                body, ctype = await thumbs.fetch(session, Path(d.name), base + "/png")
                self.assertEqual((len(body), ctype), (len(big), "image/png"))
                for path in ("/svg", "/huge"):
                    with self.assertRaises(thumbs.ThumbError) as cm:
                        await thumbs.fetch(session, Path(d.name), base + path)
                    self.assertEqual(cm.exception.status, 502)


if __name__ == "__main__":
    unittest.main()


class TestVersion(unittest.TestCase):
    def test_version_matches_config(self):
        import re
        from pathlib import Path
        from app import settings
        cfg = (Path(__file__).resolve().parents[1] / "config.yaml").read_text()
        self.assertEqual(settings.VERSION, re.search(r'^version: "([^"]+)"', cfg, re.M).group(1))
