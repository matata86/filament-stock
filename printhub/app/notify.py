"""Phone notifications (one per job, replaced by tag) and incoming HA events (actions, share)."""
import logging
import re
import time

from .ha_api import HA, HAError
from .i18n import any_lang, tr
from .printer import PRINT_FAILED
from .makerworld.urls import find_makerworld_url

log = logging.getLogger("p2st.notify")
ACTION_RE = re.compile(r"^(PRINT|CANCEL)_([0-9a-f]+)(?:_([0-9a-f]+))?$")


def fmt_duration(sec) -> str:
    sec = int(sec or 0)
    h, m = divmod(sec // 60, 60)
    return f"{h} h {m} min" if h else f"{m} min"


class Notifier:
    def __init__(self, cfg, ha: HA):
        self.cfg = cfg
        self.ha = ha
        self._click = ""

    async def _click_path(self) -> str:
        """Panel path of this add-on (sidebar URL is /<slug>)."""
        if not self._click:
            try:
                slug = (await self.ha.addon_self()).get("slug")
            except HAError:
                slug = None
            self._click = f"/{slug or 'printhub'}"
        return self._click

    async def send(self, job: dict, message: str, actions: bool = False) -> None:
        if not self.cfg.notify_service:
            return
        data = {"tag": f"job_{job['id']}", "clickAction": await self._click_path(), "channel": "printhub"}
        if actions:
            data["actions"] = [
                {"action": f"PRINT_{job['id']}_{(job.get('_') or {}).get('rev', '')}".rstrip("_"), "title": tr("Print")},
                {"action": f"CANCEL_{job['id']}", "title": tr("Cancel")},
            ]
        try:
            await self.ha.call_service("notify", self.cfg.notify_service,
                                       {"title": job.get("title") or "PrintHub", "message": message, "data": data})
        except HAError as e:
            log.warning("notification failed: %s", e)

    async def clear(self, job: dict) -> None:
        if not self.cfg.notify_service:
            return
        try:
            await self.ha.call_service("notify", self.cfg.notify_service,
                                       {"message": "clear_notification", "data": {"tag": f"job_{job['id']}"}})
        except HAError as e:
            log.warning("notifikaci nelze smazat: %s", e)

    async def job_changed(self, job: dict) -> None:
        st = job["state"]
        if st == "ready":
            res = job.get("result") or {}
            if res.get("blocking"):
                await self.send(job, tr("Sliced, but the print cannot start: {reason}", reason=res["blocking"][0]))
            else:
                await self.send(job, tr("Sliced: {time}, {weight:g} g", time=fmt_duration(res.get("time_s")), weight=res.get("weight_g", 0)), actions=True)
        elif st in ("printing", "done") or (st == "error" and job.get("error") in any_lang(PRINT_FAILED)):
            await self.clear(job)  # live.py takes over: one live notification for any print, then "done"
        elif st == "error":
            await self.send(job, tr("Error: {error}", error=job.get("error") or tr("unknown")))


class EventHandlers:
    """mobile_app_notification_action and mobile_app.share."""

    def __init__(self, jobs, mw, notifier: Notifier, ha: HA | None = None, allowed_user_id: str = ""):
        self.jobs, self.mw, self.notifier = jobs, mw, notifier
        self.ha, self.allowed_user_id = ha or notifier.ha, allowed_user_id
        self._admins: tuple[float, set] = (0.0, set())

    async def _sender_allowed(self, event: dict) -> bool:
        """Any mobile_app device can fire these events: accept only the configured user, else HA admins."""
        uid = (event.get("context") or {}).get("user_id")
        if not uid:
            return False
        if self.allowed_user_id:
            return uid == self.allowed_user_id
        ts, admins = self._admins
        if time.time() - ts > 300:
            try:
                users = await self.ha.ws_call({"type": "config/auth/list"}) or []
            except HAError as e:
                log.warning("cannot load the HA user list, event dropped: %s", e)
                return False
            admins = {u["id"] for u in users if u.get("is_active", True) and
                      (u.get("is_owner") or "system-admin" in (u.get("group_ids") or []))}
            self._admins = (time.time(), admins)
        return uid in admins

    async def handle(self, event: dict) -> None:
        etype, data = event.get("event_type"), event.get("data") or {}
        if etype not in ("mobile_app_notification_action", "mobile_app.share"):
            return
        if not await self._sender_allowed(event):
            log.warning("event %s from a user that is not allowed was dropped", etype)
            return
        if etype == "mobile_app_notification_action":
            await self._action(str(data.get("action") or ""))
        elif etype == "mobile_app.share":
            await self._share(data)

    async def _action(self, action: str) -> None:
        m = ACTION_RE.match(action)
        if not m:
            return
        kind, jid, rev = m.groups()
        job = self.jobs.jobs.get(jid)
        if not job:
            return
        try:
            if kind == "PRINT":
                if rev != job["_"].get("rev"):
                    await self.notifier.send(job, tr("The result has changed in the meantime, confirm the print again."))
                    return
                await self.jobs.print_job(jid, origin="notify")
            else:
                await self.jobs.cancel(jid)
        except Exception as e:  # noqa: BLE001 - user-facing text from ApiError
            log.warning("akce %s selhala: %s", kind, e)
            await self.notifier.send(job, tr("The action failed: {error}", error=e))

    async def _share(self, data: dict) -> None:
        url = find_makerworld_url(data.get("url"), data.get("text"), data.get("subject"))
        if not url:
            return
        fake = {"id": "share", "title": tr("Shared from MakerWorld")}
        try:
            design_id, instance_id = await self.jobs.resolve(url)
            job = await self.jobs.create_from_design(design_id, instance_id, 1, source="share")
            await self.notifier.send(job, tr("Model received, downloading and slicing."))
        except Exception as e:  # noqa: BLE001
            log.warning("share failed: %s", e)
            await self.notifier.send(fake, tr("Could not process the share: {error}", error=e))
