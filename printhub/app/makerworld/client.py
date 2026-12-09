"""Client for api.bambulab.com/v1 (MakerWorld). Honest UA, 1 request/s, cache, 401/418/code -1 handling."""
import asyncio
import json
import logging
import random
import time
from pathlib import Path

import aiohttp
from yarl import URL

from ..i18n import tr
from ..logsafe import mask_email
from ..settings import USER_AGENT
from ..store import AuthStore
from .errors import MwAuthError, MwCooloff, MwError, MwLimit
from .urls import host_allowed, instance_compat, is_p2s_instance, is_p2s_other

log = logging.getLogger("p2st.mw")

BASE = "https://api.bambulab.com/v1"
COOLOFF_S = 6 * 3600
CACHE_TTL = 600
MIN_INTERVAL = 1.0
MAX_DOWNLOAD = 300 * 1024 * 1024
PAGE = 20


def _pick(d: dict, *keys, default=None):
    for k in keys:
        v = d.get(k)
        if v not in (None, ""):
            return v
    return default


def _hits(data) -> list:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("hits", "designs", "list", "items", "data", "records"):
            v = data.get(k)
            if isinstance(v, list):
                return v
            if isinstance(v, dict):
                inner = _hits(v)
                if inner:
                    return inner
    return []


def normalize_item(raw: dict) -> dict | None:
    d = raw.get("design") if isinstance(raw.get("design"), dict) else raw
    did = _pick(d, "id", "designId")
    if did is None:
        return None
    author = d.get("designCreator") or d.get("creator") or d.get("author") or {}
    return {
        "id": did,
        "title": str(_pick(d, "title", "name", default="")),
        "thumb": _pick(d, "cover", "coverUrl", "thumbnail", default=None),
        "author": str(author.get("name") if isinstance(author, dict) else author or ""),
        "likes": int(_pick(d, "likeCount", "likes", default=0) or 0),
        "downloads": int(_pick(d, "downloadCount", "downloads", default=0) or 0),
        "liked": bool(d.get("hasLike")),
        "collected": bool(d.get("hasCollect")),
    }


def normalize_collection(c: dict) -> dict:
    covers = [u for u in (c.get("designCover") or []) if isinstance(u, str) and u][:4]
    if not covers and isinstance(c.get("cover"), str) and c["cover"]:
        covers = [c["cover"]]
    return {
        "id": c["id"],
        "title": str(c.get("titleTranslated") or c.get("title") or ""),
        "count": int(c.get("designCnt") or 0),
        "covers": covers,
        "default": bool(c.get("isDefault")),
    }


def normalize_task(t: dict) -> dict:
    """Cloud print task (user-service/my/tasks). status 2 = finished, 3 = not finished (cancelled or failed)."""
    num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None
    return {
        "id": t.get("id"),
        "design_id": t.get("designId") or None,
        "instance_id": t.get("instanceId") or None,
        "title": str(_pick(t, "designTitleTranslated", "designTitle", "title", default="")),
        "profile": str(_pick(t, "instanceTitleTranslated", "instanceTitle", default="")),
        "thumb": t.get("cover") or None,
        "status": t.get("status"),
        "start": t.get("startTime") or None,
        "end": t.get("endTime") or None,
        "weight_g": num(t.get("weight")),
        "time_s": num(t.get("costTime")),
        "device": str(t.get("deviceName") or ""),
    }


def normalize_design(data: dict) -> dict:
    d = data.get("design") if isinstance(data.get("design"), dict) else data
    insts = d.get("instances") or data.get("instances") or []
    d = dict(d, instances=[i for i in insts if isinstance(i, dict)])
    return d


def normalize_instance(inst: dict, design: dict) -> dict:
    plates = _pick(inst, "plates", "plateCount", "plateNum")
    if isinstance(plates, list):
        plates = len(plates)
    names = []
    for e in instance_compat(inst, design):
        n = e.get("devProductName") or e.get("devModelName")
        if n and n not in names:
            names.append(str(n))
    need_ams = inst.get("needAms")
    return {
        "id": inst.get("id"),
        "title": str(_pick(inst, "title", "name", default="")),
        "thumb": _pick(inst, "cover", "coverUrl", default=None),
        "p2s": is_p2s_instance(inst, design),
        "p2s_other": is_p2s_other(inst, design),
        "printers": names,
        "time_s": int(inst["prediction"]) if isinstance(inst.get("prediction"), (int, float)) and inst["prediction"] else None,
        "weight_g": float(inst["weight"]) if isinstance(inst.get("weight"), (int, float)) and inst["weight"] else None,
        "plates": int(plates) if isinstance(plates, (int, float)) else None,
        "need_ams": bool(need_ams) if need_ams is not None else None,
    }


class MakerWorld:
    def __init__(self, session: aiohttp.ClientSession, auth: AuthStore, base: str = BASE):
        self.base = base
        self.s = session
        self.auth = auth
        self.cooloff_until = 0.0
        self._gate = asyncio.Lock()
        self._last = 0.0
        self._cache: dict = {}

    # --- low level -------------------------------------------------------------------------------

    async def _request(self, method: str, path: str, *, params=None, body=None, authed=True, cache=False):
        now = time.time()
        if now < self.cooloff_until:
            hours = int((self.cooloff_until - now) / 3600) + 1
            raise MwCooloff(tr("Bambu asks for a captcha, communication is paused for a while (about {hours} h). Try again later.", hours=hours))
        key = (method, path, tuple(sorted((params or {}).items())), self.auth.token if authed else "")
        if cache:
            hit = self._cache.get(key)
            if hit and now - hit[0] < CACHE_TTL:
                return hit[1]
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        token = self.auth.token if authed else ""
        if token:
            headers["Authorization"] = f"Bearer {token}"
        async with self._gate:
            wait = MIN_INTERVAL - (time.time() - self._last)
            if wait > 0:
                await asyncio.sleep(wait)
            try:
                async with self.s.request(
                    method, f"{self.base}/{path}", params=params, json=body, headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30), allow_redirects=False,
                ) as r:
                    status = r.status
                    raw = await r.read()
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                raise MwError(tr("MakerWorld is not reachable ({err}).", err=type(e).__name__)) from e
            finally:
                self._last = time.time()
        try:
            data = json.loads(raw.decode("utf-8", "replace")) if raw[:1] in (b"{", b"[") else None
        except ValueError:
            data = None
        code = data.get("code") if isinstance(data, dict) else None
        if status == 418:
            self.cooloff_until = time.time() + COOLOFF_S
            log.warning("HTTP 418 (captcha), cooloff 6 h")
            raise MwCooloff(tr("Bambu asks for a captcha, communication is paused for 6 hours."))
        if status == 401:
            if token:
                self.auth.clear()
                raise MwAuthError(tr("The MakerWorld sign-in expired, sign in again."))
            raise MwAuthError(tr("Wrong code or e-mail."))
        if status == 400 and code == -1:
            raise MwLimit(tr("The daily MakerWorld download limit was reached. Try again tomorrow."))
        if status >= 400:
            raise MwError(tr("MakerWorld returned error {status}.", status=status))
        if cache:
            if len(self._cache) > 200:
                self._cache.clear()
            self._cache[key] = (time.time(), data)
        return data

    # --- login -----------------------------------------------------------------------------------

    async def send_code(self, email: str) -> None:
        await self._request("POST", "user-service/user/sendemail/code", body={"email": email, "type": "codeLogin"}, authed=False)

    async def login_code(self, email: str, code: str) -> str:
        data = await self._request("POST", "user-service/user/login", body={"account": email, "code": code}, authed=False)
        return await self._finish_login(email, data)

    async def login_password(self, email: str, password: str) -> str:
        data = await self._request("POST", "user-service/user/login", body={"account": email, "password": password}, authed=False)
        kind = (data or {}).get("loginType")
        if kind == "verifyCode":
            await self.send_code(email)
            raise MwError(tr("A code was sent to your e-mail, enter it instead of the password."), 400)
        if kind == "tfa":
            raise MwError(tr("The account uses two-factor authentication, sign in with an e-mail code."), 400)
        return await self._finish_login(email, data)

    async def _finish_login(self, email: str, data) -> str:
        token = (data or {}).get("accessToken")
        if not token:
            raise MwError(tr("Sign-in failed (answer without a token)."), 400)
        expires = int(time.time()) + int(data.get("expiresIn") or 7776000)
        user = mask_email(email)
        self.auth.set(token, user, None, expires)
        try:
            prof = await self._request("GET", "design-user-service/my/profile")
            uid = _pick(prof or {}, "uid", "userId", "id")
            name = _pick(prof or {}, "name", "nickname", "handle")
            self.auth.update(uid=uid, user=str(name) if name else user)
        except MwError as e:
            log.warning("profile not loaded after login: %s", e)
        return self.auth.data.get("user", user)

    def logout(self) -> None:
        self.auth.clear()

    # --- browsing --------------------------------------------------------------------------------

    def _page(self, data, offset: int, limit: int = PAGE) -> dict:
        items = [i for i in (normalize_item(h) for h in _hits(data) if isinstance(h, dict)) if i]
        total = data.get("total") if isinstance(data, dict) else None
        if isinstance(total, int):
            nxt = offset + len(items) if offset + len(items) < total and items else None
        else:
            nxt = offset + len(items) if len(items) >= limit else None
        return {"items": items, "next_offset": nxt}

    async def search(self, q: str, offset: int = 0) -> dict:
        p = {"keyword": q, "limit": PAGE, "offset": offset, "orderBy": "score"}
        return self._page(await self._request("GET", "search-service/select/design2", params=p, cache=True), offset)

    async def trending(self, offset: int = 0) -> dict:
        p = {"navKey": "Trending", "limit": PAGE, "offset": offset}
        return self._page(await self._request("GET", "search-service/select/design/nav", params=p, cache=True), offset)

    async def foryou(self, offset: int = 0) -> dict:
        """Personal recommendations; the seed keeps paging stable and is renewed on the first page."""
        self._need_login()
        if offset == 0 or not getattr(self, "_seed", None):
            self._seed = random.randint(100_000_000, 999_999_999)
        p = {"limit": PAGE, "offset": offset, "seed": self._seed, "acceptTypes": "0"}
        return self._page(await self._request("GET", "design-recommend-service/my/for-you", params=p), offset)

    async def popular(self, offset: int = 0) -> dict:
        """Most liked models of all time."""
        p = {"orderBy": "likeCount", "designType": 0, "limit": PAGE, "offset": offset}
        return self._page(await self._request("GET", "search-service/select/design2", params=p, cache=True), offset)

    async def likes(self, offset: int = 0) -> dict:
        self._need_login()
        p = {"limit": PAGE, "offset": offset}
        return self._page(await self._request("GET", "design-service/my/design/like", params=p, cache=True), offset)

    async def favorites(self, offset: int = 0) -> dict:
        self._need_login()
        uid = self.auth.data.get("uid")
        if not uid:
            prof = await self._request("GET", "design-user-service/my/profile", cache=True)
            uid = _pick(prof or {}, "uid", "userId", "id")
            if uid:
                self.auth.update(uid=uid)
        if not uid:
            raise MwError(tr("Could not determine the user id."))
        p = {"limit": PAGE, "offset": offset}
        return self._page(await self._request("GET", f"design-service/favorites/designs/{uid}", params=p, cache=True), offset)

    async def history(self, offset: int = 0) -> dict:
        """Recently viewed designs."""
        self._need_login()
        p = {"limit": PAGE, "offset": offset}
        return self._page(await self._request("GET", "design-service/my/design/history", params=p, cache=True), offset)

    async def collections(self) -> list[dict]:
        self._need_login()
        data = await self._request("GET", "design-service/my/favorites/listlite", cache=True)
        out = [normalize_collection(c) for c in _hits(data) if isinstance(c, dict) and c.get("id") is not None]
        return sorted(out, key=lambda c: not c["default"])

    async def collection(self, collection_id, offset: int = 0) -> dict:
        self._need_login()
        p = {"limit": PAGE, "offset": offset}
        path = f"design-service/favorites/{int(collection_id)}/designs"
        return self._page(await self._request("GET", path, params=p, cache=True), offset)

    async def prints(self, offset: int = 0) -> dict:
        """Cloud print history; prints sent over LAN (LAN Only mode) never appear here."""
        self._need_login()
        data = await self._request("GET", "user-service/my/tasks", params={"limit": PAGE, "offset": offset}, cache=True)
        items = [normalize_task(t) for t in _hits(data) if isinstance(t, dict) and t.get("id") is not None]
        total = data.get("total") if isinstance(data, dict) else None
        more = offset + len(items) < total if isinstance(total, int) else len(items) >= PAGE
        return {"items": items, "next_offset": offset + len(items) if items and more else None}

    # --- writes: like and collections (each clears the read cache) ---------------------------------

    async def set_like(self, design_id, on: bool) -> None:
        self._need_login()
        await self._request("POST" if on else "DELETE", f"design-service/design/{int(design_id)}/like")
        self._cache.clear()

    async def design_collections(self, design_id) -> list[int]:
        """Ids of my collections that hold the design (fresh read, never cached)."""
        self._need_login()
        d = await self._request("GET", "design-service/my/design/favoriteslist", params={"designId": int(design_id)})
        ids = d.get("favoritesIds") if isinstance(d, dict) else None
        if ids is None and isinstance(d, dict) and "favoritesIds" in d:
            ids = []  # null = in no collection (seen live 2026-12-08)
        if not isinstance(ids, list):
            raise MwError(tr("MakerWorld did not return the collections of the model."))
        return [int(i) for i in ids if isinstance(i, (int, str)) and str(i).isdigit()]

    async def set_collection(self, design_id, collection_id: int, on: bool) -> list[int]:
        """Add to / remove from one collection. The PUT replaces the whole membership, so read it fresh first."""
        mine = {c["id"] for c in await self.collections()}
        if int(collection_id) not in mine:
            raise MwError(tr("This collection does not belong to your account."))
        current = await self.design_collections(design_id)
        wanted = sorted(set(current) | {int(collection_id)}) if on else [i for i in current if i != int(collection_id)]
        if wanted != current:
            body = {"designId": int(design_id), "favoritesIds": wanted}
            await self._request("PUT", "design-service/my/design/favoriteslist", body=body)
            self._cache.clear()
        return wanted

    def _need_login(self) -> None:
        if not self.auth.logged_in:
            raise MwAuthError(tr("You are not signed in to MakerWorld."))

    # --- design and download ---------------------------------------------------------------------

    async def design(self, design_id) -> dict:
        data = await self._request("GET", f"design-service/design/{int(design_id)}", cache=True)
        return normalize_design(data or {})

    async def download_url(self, instance_id) -> str:
        data = await self._request("GET", f"design-service/instance/{int(instance_id)}/f3mf", params={"type": "download"})
        url = (data or {}).get("url")
        if not url or not host_allowed(url):
            raise MwError(tr("MakerWorld did not return a valid download link for the model."))
        return url

    async def download(self, url: str, dest: Path) -> int:
        """Fetch a signed URL byte-exact: no Authorization, no redirects, no URL rewriting, whitelisted host."""
        if not host_allowed(url):
            raise MwError(tr("The download link points to a server that is not allowed."))
        size = 0
        try:
            async with self.s.get(
                URL(url, encoded=True), headers={"User-Agent": USER_AGENT}, allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=300, sock_read=60),
            ) as r:
                if r.status != 200:
                    raise MwError(tr("Downloading the model failed (HTTP {status}).", status=r.status))
                dest.parent.mkdir(parents=True, exist_ok=True)
                with open(dest, "wb") as f:
                    async for chunk in r.content.iter_chunked(1 << 16):
                        size += len(chunk)
                        if size > MAX_DOWNLOAD:
                            raise MwError(tr("The model is too large."))
                        f.write(chunk)
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise MwError(tr("Downloading the model failed ({err}).", err=type(e).__name__)) from e
        return size
