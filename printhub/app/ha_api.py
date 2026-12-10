"""Home Assistant access through the Supervisor proxy: REST, one-shot and subscription websockets."""
import asyncio
import logging
from pathlib import Path

import aiohttp

from .i18n import tr


log = logging.getLogger("p2st.ha")


class HAError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class HA:
    def __init__(self, session: aiohttp.ClientSession, cfg):
        self.s = session
        self.cfg = cfg
        self._tasks: set = set()  # strong refs: the loop keeps only weak ones

    @property
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.cfg.supervisor_token}", "Content-Type": "application/json"}

    async def _req(self, method: str, url: str, body=None, timeout: float = 20):
        try:
            async with self.s.request(method, url, json=body, headers=self._headers,
                                      timeout=aiohttp.ClientTimeout(total=timeout)) as r:
                text = await r.text()
                if r.status == 404 and method == "GET":
                    return None
                if r.status >= 400:
                    raise HAError(tr("Home Assistant returned HTTP {status}", status=r.status), r.status)
                try:
                    return await r.json(content_type=None) if text else None
                except ValueError:
                    return text
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise HAError(tr("Home Assistant is not reachable ({err})", err=type(e).__name__)) from e

    async def get_state(self, entity_id: str) -> dict | None:
        return await self._req("GET", f"{self.cfg.core_api}/states/{entity_id}")

    async def config(self) -> dict:
        return await self._req("GET", f"{self.cfg.core_api}/config") or {}

    async def get_bytes(self, path: str, limit: int = 8 * 1024 * 1024) -> tuple[bytes, str]:
        """Binary GET from the core API (camera/image proxy); images only."""
        try:
            async with self.s.get(f"{self.cfg.core_api}/{path}", headers=self._headers,
                                  timeout=aiohttp.ClientTimeout(total=15)) as r:
                ctype = r.headers.get("Content-Type", "").split(";")[0].strip().lower()
                if r.status != 200 or not ctype.startswith("image/") or ctype == "image/svg+xml":
                    raise HAError(tr("Image not available (HTTP {status})", status=r.status), r.status)
                body = await r.content.read(limit + 1)
                if len(body) > limit:
                    raise HAError(tr("Image is too large."))
                return body, ctype
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise HAError(tr("Home Assistant is not reachable ({err})", err=type(e).__name__)) from e

    async def get_json(self, path: str, timeout: float = 30):
        """GET from the core API, parsed JSON (None when HA answers 404)."""
        return await self._req("GET", f"{self.cfg.core_api}/{path}", None, timeout)

    async def download(self, path: str, dest: Path, limit: int = 200 * 1024 * 1024) -> int:
        """Stream a binary file from the core API to dest (written as .part, renamed when complete). Returns its size."""
        part = dest.with_name(dest.name + ".part")
        try:
            async with self.s.get(f"{self.cfg.core_api}/{path}", headers=self._headers,
                                  timeout=aiohttp.ClientTimeout(total=900, sock_read=60)) as r:
                if r.status != 200:
                    raise HAError(tr("Home Assistant returned HTTP {status}", status=r.status), r.status)
                size = 0
                with open(part, "wb") as f:
                    async for chunk in r.content.iter_chunked(1 << 20):
                        size += len(chunk)
                        if size > limit:
                            raise HAError(tr("The file is too large."))
                        f.write(chunk)
            part.replace(dest)
            return size
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise HAError(tr("Home Assistant is not reachable ({err})", err=type(e).__name__)) from e
        finally:
            part.unlink(missing_ok=True)

    async def call_service(self, domain: str, service: str, data: dict):
        return await self._req("POST", f"{self.cfg.core_api}/services/{domain}/{service}", data)

    async def template(self, tpl: str) -> str:
        return str(await self._req("POST", f"{self.cfg.core_api}/template", {"template": tpl}) or "").strip()

    async def post(self, path: str, data: dict, timeout: float = 20):
        return await self._req("POST", f"{self.cfg.core_api}/{path}", data, timeout)

    async def addon_self(self) -> dict:
        data = await self._req("GET", f"{self.cfg.supervisor_api}/addons/self/info")
        return (data or {}).get("data") or {}

    async def _ws_open(self):
        ws = await self.s.ws_connect(self.cfg.core_ws, heartbeat=30)
        await ws.receive_json()  # auth_required
        await ws.send_json({"type": "auth", "access_token": self.cfg.supervisor_token})
        if (await ws.receive_json()).get("type") != "auth_ok":
            await ws.close()
            raise HAError(tr("The Home Assistant websocket refused authorization"))
        return ws

    async def ws_call(self, msg: dict):
        """One-shot websocket command, returns the result payload."""
        try:
            ws = await self._ws_open()
            try:
                await ws.send_json({"id": 1, **msg})
                while True:
                    m = await asyncio.wait_for(ws.receive_json(), 20)
                    if m.get("id") == 1 and m.get("type") == "result":
                        if not m.get("success"):
                            raise HAError(tr("Websocket command failed"))
                        return m.get("result")
            finally:
                await ws.close()
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise HAError(tr("Home Assistant websocket failed ({err})", err=type(e).__name__)) from e

    async def listen(self, events: list[str], handler) -> None:
        """Subscribe to events forever (reconnects with backoff); handler(event_dict) runs as a task."""
        backoff = 2
        while True:
            try:
                ws = await self._ws_open()
                try:
                    for i, e in enumerate(events, 1):
                        await ws.send_json({"id": i, "type": "subscribe_events", "event_type": e})
                    backoff = 2
                    log.info("HA event subscription running: %s", ", ".join(events))
                    async for m in ws:
                        if m.type != aiohttp.WSMsgType.TEXT:
                            continue
                        data = m.json()
                        if data.get("type") == "event":
                            t = asyncio.create_task(self._safe(handler, data["event"]))
                            self._tasks.add(t)
                            t.add_done_callback(self._tasks.discard)
                finally:
                    await ws.close()
            except asyncio.CancelledError:
                raise
            except Exception as e:  # noqa: BLE001
                log.warning("HA event subscription failed (%s), retrying in %d s", type(e).__name__, backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)

    @staticmethod
    async def _safe(handler, event) -> None:
        try:
            await handler(event)
        except Exception:  # noqa: BLE001
            log.exception("event handling failed")
