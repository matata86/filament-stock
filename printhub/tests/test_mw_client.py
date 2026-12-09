"""MakerWorld client against a local mock API: login, error mapping, paging, cooloff, download whitelist."""
import tempfile
import unittest
from pathlib import Path

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer

from app.makerworld.client import MakerWorld, normalize_instance
from app.makerworld.errors import MwAuthError, MwCooloff, MwError, MwLimit
from app.store import AuthStore


class MwClient(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.behaviour = {}
        self.seen = []
        app = web.Application()
        app.router.add_route("*", "/{tail:.*}", self.handle)
        self.server = TestServer(app)
        await self.server.start_server()
        self.session = aiohttp.ClientSession()
        self.auth = AuthStore(Path(self.tmp.name) / "auth.json")
        self.mw = MakerWorld(self.session, self.auth, base=f"http://127.0.0.1:{self.server.port}")
        self.mw._last = 1e18 * -1  # no rate-limit sleeping in tests
        import app.makerworld.client as c
        self._old = c.MIN_INTERVAL
        c.MIN_INTERVAL = 0

    async def asyncTearDown(self):
        import app.makerworld.client as c
        c.MIN_INTERVAL = self._old
        await self.session.close()
        await self.server.close()
        self.tmp.cleanup()

    async def handle(self, r: web.Request):
        path = r.match_info["tail"]
        self.seen.append((r.method, path, dict(r.headers), dict(r.query)))
        b = self.behaviour.get(path)
        if callable(b):
            b = b(r)
        if b is None:
            return web.json_response({})
        status, data = b
        return web.json_response(data, status=status)

    async def test_login_stores_token_securely(self):
        self.behaviour["user-service/user/login"] = (200, {"accessToken": "TOK", "expiresIn": 7776000})
        self.behaviour["design-user-service/my/profile"] = (200, {"uid": 4711, "name": "martin"})
        user = await self.mw.login_code("user@example.com", "123456")
        self.assertEqual(user, "martin")
        self.assertTrue(self.auth.logged_in)
        p = Path(self.tmp.name) / "auth.json"
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        text = p.read_text()
        self.assertNotIn("123456", text)
        self.assertNotIn("user@example.com", text)
        login = next(s for s in self.seen if s[1] == "user-service/user/login")
        self.assertEqual(login[2]["User-Agent"], "p2s-ha-addon/0.1")
        self.assertNotIn("Authorization", login[2])
        self.mw.logout()
        self.assertFalse(p.exists())

    async def test_401_logs_out(self):
        self.auth.set("OLD", "u", 1, None)
        self.behaviour["design-service/design/5"] = (401, {"code": 4, "error": "Please login."})
        with self.assertRaises(MwAuthError):
            await self.mw.design(5)
        self.assertFalse(self.auth.logged_in)

    async def test_418_cooloff(self):
        self.behaviour["search-service/select/design2"] = (418, {"captchaId": "x"})
        with self.assertRaises(MwCooloff):
            await self.mw.search("x")
        self.seen.clear()
        with self.assertRaises(MwCooloff):
            await self.mw.search("y")
        self.assertEqual(self.seen, [])  # no further request during cooloff
        self.assertGreater(self.mw.cooloff_until - __import__("time").time(), 5 * 3600)

    async def test_daily_limit(self):
        self.behaviour["design-service/instance/9/f3mf"] = (400, {"code": -1})
        with self.assertRaises(MwLimit):
            await self.mw.download_url(9)

    async def test_download_url_whitelist(self):
        self.behaviour["design-service/instance/9/f3mf"] = (200, {"name": "a", "url": "https://evil.com/a.3mf"})
        with self.assertRaises(MwError):
            await self.mw.download_url(9)
        with self.assertRaises(MwError):
            await self.mw.download("https://evil.com/a.3mf", Path(self.tmp.name) / "x.3mf")
        self.behaviour["design-service/instance/9/f3mf"] = (200, {"name": "a", "url": "https://makerworld.bblmw.com/a.3mf?sig=1"})
        self.assertEqual(await self.mw.download_url(9), "https://makerworld.bblmw.com/a.3mf?sig=1")

    async def test_search_paging_and_cache(self):
        hits = [{"id": i, "title": f"M{i}", "cover": "https://public-cdn.bblmw.com/c.png",
                 "designCreator": {"name": "A"}, "likeCount": 3, "downloadCount": 9} for i in range(20)]
        self.behaviour["search-service/select/design2"] = (200, {"total": 45, "hits": hits})
        page = await self.mw.search("kostka", 0)
        self.assertEqual(len(page["items"]), 20)
        self.assertEqual(page["next_offset"], 20)
        self.assertEqual(page["items"][0], {"id": 0, "title": "M0", "thumb": "https://public-cdn.bblmw.com/c.png",
                                            "author": "A", "likes": 3, "downloads": 9,
                                            "liked": False, "collected": False})
        await self.mw.search("kostka", 0)
        self.assertEqual(len([s for s in self.seen if "design2" in s[1]]), 1)  # cached
        self.behaviour["search-service/select/design2"] = (200, {"total": 45, "hits": hits[:5]})
        self.assertIsNone((await self.mw.search("kostka", 40))["next_offset"])

    async def test_foryou_seed_stable_across_pages(self):
        with self.assertRaises(MwAuthError):
            await self.mw.foryou(0)
        self.auth.set("T", "u", 77, None)
        hits = [{"type": 0, "design": {"id": i, "title": f"D{i}"}} for i in range(20)]
        self.behaviour["design-recommend-service/my/for-you"] = (200, {"hits": hits, "seed": 1})
        first = await self.mw.foryou(0)
        self.assertEqual(first["items"][0]["id"], 0)
        self.assertEqual(first["next_offset"], 20)
        await self.mw.foryou(20)
        q1, q2 = self.seen[-2][3], self.seen[-1][3]
        self.assertEqual(q1["seed"], q2["seed"])
        self.assertEqual((q1["acceptTypes"], q2["offset"]), ("0", "20"))

    async def test_popular_orders_by_likes(self):
        self.behaviour["search-service/select/design2"] = (200, {"hits": [{"id": 9, "title": "P"}], "total": 1})
        r = await self.mw.popular(0)
        self.assertEqual(r["items"][0]["id"], 9)
        self.assertEqual(self.seen[-1][3]["orderBy"], "likeCount")

    async def test_likes_need_login_and_unwrap(self):
        with self.assertRaises(MwAuthError):
            await self.mw.likes(0)
        self.auth.set("T", "u", 77, None)
        self.behaviour["design-service/my/design/like"] = (200, {"hits": [{"design": {"id": 5, "title": "W"}}]})
        self.behaviour["design-service/favorites/designs/77"] = (200, {"hits": [{"id": 6, "title": "F"}], "total": 1})
        self.assertEqual((await self.mw.likes(0))["items"][0]["id"], 5)
        fav = await self.mw.favorites(0)
        self.assertEqual(fav["items"][0]["title"], "F")
        self.assertIsNone(fav["next_offset"])
        self.assertEqual(self.seen[-1][2]["Authorization"], "Bearer T")

    async def test_design_instances(self):
        self.behaviour["design-service/design/1"] = (200, {"id": 1, "title": "T", "license": "BY", "instances": [
            {"id": 11, "title": "A1 profil", "prediction": 3600, "weight": 12.5, "needAms": True,
             "extention": {"modelInfo": {"compatibility": {"devModelName": "N2S", "devProductName": "A1"}}}},
            {"id": 12, "title": "P2S profil", "profileId": 99, "prediction": 100, "weight": 1.0,
             "extention": {"modelInfo": {"compatibility": {"devModelName": "N7", "devProductName": "P2S"}}}},
        ]})
        d = await self.mw.design(1)
        i0, i1 = (normalize_instance(i, d) for i in d["instances"])
        self.assertFalse(i0["p2s"])
        self.assertTrue(i1["p2s"])
        self.assertEqual((i0["time_s"], i0["weight_g"], i0["need_ams"], i0["printers"]), (3600, 12.5, True, ["A1"]))
        self.assertIsNone(i1["need_ams"])
        self.assertIsNone(i1["plates"])


if __name__ == "__main__":
    unittest.main()


class MwCollections(MwClient):
    """Collections: the favoriteslist PUT replaces the whole membership, so it must be read-modify-write."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.auth.update(token="TOK", user="martin", uid=4711)
        self.behaviour["design-service/my/favorites/listlite"] = (200, {"total": 2, "hits": [
            {"id": 20, "title": "Dílna", "designCnt": 3, "designCover": ["https://a.bblmw.com/x"]},
            {"id": 10, "title": "Default Collection", "designCnt": 101, "isDefault": True, "designCover": []}]})
        self.behaviour["design-service/my/design/favoriteslist"] = (200, {"designId": 5, "favoritesIds": [10]})
        self.puts = []

    async def handle(self, r):
        if r.method == "PUT":
            self.seen.append((r.method, r.match_info["tail"], dict(r.headers), dict(r.query)))
            self.puts.append(await r.json())
            return web.json_response({})
        return await super().handle(r)

    async def test_list_default_first(self):
        cols = await self.mw.collections()
        self.assertEqual([c["id"] for c in cols], [10, 20])
        self.assertTrue(cols[0]["default"])
        self.assertEqual(cols[1], {"id": 20, "title": "Dílna", "count": 3, "covers": ["https://a.bblmw.com/x"], "default": False})

    async def test_add_keeps_other_collections(self):
        self.assertEqual(await self.mw.set_collection(5, 20, True), [10, 20])
        self.assertEqual(self.puts, [{"designId": 5, "favoritesIds": [10, 20]}])

    async def test_remove_only_that_collection(self):
        self.behaviour["design-service/my/design/favoriteslist"] = (200, {"designId": 5, "favoritesIds": [10, 20]})
        self.assertEqual(await self.mw.set_collection(5, 10, False), [20])
        self.assertEqual(self.puts, [{"designId": 5, "favoritesIds": [20]}])

    async def test_null_membership_means_none(self):
        self.behaviour["design-service/my/design/favoriteslist"] = (200, {"designId": 5, "favoritesIds": None})
        self.assertEqual(await self.mw.design_collections(5), [])
        self.assertEqual(await self.mw.set_collection(5, 10, True), [10])
        self.assertEqual(self.puts, [{"designId": 5, "favoritesIds": [10]}])

    async def test_noop_sends_nothing(self):
        await self.mw.set_collection(5, 10, True)
        self.assertEqual(self.puts, [])

    async def test_foreign_collection_rejected(self):
        with self.assertRaises(MwError):
            await self.mw.set_collection(5, 999, True)
        self.assertEqual(self.puts, [])

    async def test_bad_membership_answer_never_puts(self):
        self.behaviour["design-service/my/design/favoriteslist"] = (200, {"designId": 5})
        with self.assertRaises(MwError):
            await self.mw.set_collection(5, 20, True)
        self.assertEqual(self.puts, [])

    async def test_like_methods_and_cache_cleared(self):
        self.mw._cache[("x",)] = (1e18, {})
        await self.mw.set_like(5, True)
        await self.mw.set_like(5, False)
        likes = [(m, p) for m, p, *_ in self.seen if p.endswith("/like")]
        self.assertEqual(likes, [("POST", "design-service/design/5/like"), ("DELETE", "design-service/design/5/like")])
        self.assertEqual(self.mw._cache, {})

    async def test_prints_paging_and_fields(self):
        self.behaviour["user-service/my/tasks"] = (200, {"total": 21, "hits": [
            {"id": i, "designId": 7, "designTitle": "Jelen", "instanceTitle": "0.2mm", "status": 2, "weight": 12.5,
             "costTime": 3600, "startTime": "2026-12-01T10:00:00Z", "cover": "https://x.s3.us-west-2.amazonaws.com/a"}
            for i in range(20)]})
        r = await self.mw.prints(0)
        self.assertEqual(r["next_offset"], 20)
        self.assertEqual(r["items"][0]["title"], "Jelen")
        self.assertEqual(r["items"][0]["weight_g"], 12.5)
        r = await self.mw.prints(20)
        self.assertIsNone(r["next_offset"])  # 20 + 20 >= 21

    async def test_history_unwraps_design(self):
        self.behaviour["design-service/my/design/history"] = (200, {"total": 1, "hits": [
            {"design": {"id": 9, "title": "Žába", "hasLike": True, "hasCollect": False}, "updateTime": "x"}]})
        r = await self.mw.history(0)
        self.assertEqual((r["items"][0]["id"], r["items"][0]["liked"], r["items"][0]["collected"]), (9, True, False))


for _n in dir(MwClient):  # MwCollections reuses the mock server only, not the base tests
    if _n.startswith("test_") and _n not in vars(MwCollections):
        setattr(MwCollections, _n, None)
