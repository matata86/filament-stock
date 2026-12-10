"""Live print status for the phone: Android Live Update notification and a PNG card for the HA Picture widget.

Polls the printer every POLL seconds. While printing it keeps one ongoing notification (tag p2s_live) with a
progress bar and countdown; on finish/failure it swaps it for a normal notification with the last camera frame (cover without camera).
The card (media/p2s/karta.png) is redrawn when what it shows changes; HA shows it via a local_file camera.
"""
import asyncio
import io
import logging
import os
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .ha_api import HAError
from .i18n import tr
from .notify import fmt_duration
from .printer import ACTIVE_STATES, IDLE_STATES

log = logging.getLogger("p2st.live")
POLL = 30
# HA cloud push allows 500 notifications a day: progress-only updates at most every 5 % and 3 min
STEP_PCT, MIN_GAP = 5, 180
TAG = "p2s_live"
ACCENT_HEX = "#00AE42"
STATE_TEXT = {"prepare": "Preparing", "running": "Printing", "pause": "Paused",
              "finish": "Finished", "failed": "Failed", "idle": "Printer idle"}  # msgids, shown through tr()


def _tz():
    try:
        return ZoneInfo(os.environ.get("TZ") or "Europe/Prague")
    except Exception:  # noqa: BLE001 - no tzdata: UTC is still better than crashing
        return timezone.utc


def end_epoch(end: str | None) -> int | None:
    try:
        return int(datetime.fromisoformat(str(end)).timestamp())
    except (TypeError, ValueError):
        return None


def clock(epoch: int | None) -> str:
    return datetime.fromtimestamp(epoch, _tz()).strftime("%H:%M") if epoch else ""


def bar_color(slots) -> str:
    """Colour of the active AMS slot; near-white/black or unknown falls back to the accent (bar must stay visible)."""
    act = next((s for s in slots or [] if s.get("active") and not s.get("empty")), None)
    c = (act or {}).get("color") or ""
    try:
        r, g, b = (int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return ACCENT_HEX
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    return c[:7].upper() if 0.12 < lum < 0.85 else ACCENT_HEX


def live_payload(info: dict, cover_url: str, click: str) -> dict:
    """notify data for an Android Live Update (no image/persistent/group: they cancel promotion)."""
    st = info["state"]
    pct = int(info.get("progress") or 0)
    end = end_epoch(info.get("end"))
    rem = fmt_duration((info.get("remaining_h") or 0) * 3600)
    parts = [f"{pct} %"]
    if st == "running":
        if end:  # the countdown next to the title already shows the remaining time
            parts.append(tr("done at {time}", time=clock(end)))
        else:
            parts.append(tr("{time} left", time=rem))
    else:
        parts.append(tr(STATE_TEXT.get(st, st)).lower())
    if info.get("layers"):
        parts.append(tr("layer {layer}/{layers}", layer=int(info.get("layer") or 0), layers=int(info["layers"])))
    data = {"tag": TAG, "live_update": True, "alert_once": True, "sticky": True, "channel": "p2s_live",
            "notification_icon": "mdi:printer-3d", "color": ACCENT_HEX, "progress": pct, "progress_max": 100,
            "clickAction": click}
    if st == "running" and end:
        data.update(chronometer=True, when=end)
    if cover_url:
        data["icon_url"] = cover_url
    # styled progress (app 2026.12+, Android 16+; older apps ignore the keys): bar in the colour of the
    # filament being printed, nozzle riding on it, printer and finish flag at the ends
    c = bar_color(info.get("slots"))
    data.update(progress_segments=[{"length": 100, "color": c}], progress_tracker_icon="mdi:printer-3d-nozzle",
                progress_tracker_color=c, progress_start_icon="mdi:printer-3d", progress_end_icon="mdi:flag-checkered")
    title = info.get("job") or info.get("name") or "PrintHub"
    if "when" in data:  # Android draws the countdown right after the title with no gap
        title += " · \u2060"  # word joiner keeps the trailing space from being trimmed
    return {"title": title, "message": " · ".join(parts), "data": data}


class Live:
    def __init__(self, cfg, ha, printer, notifier, card_path):
        self.cfg, self.ha, self.printer, self.notifier = cfg, ha, printer, notifier
        self.card_path = card_path
        self._sent = ("init", -1)  # (state, pct) of the last live notification; init: clear a leftover after restart
        self._sent_at = 0.0
        self._end = None  # finish/failed waiting to be announced
        self._prev_state = None
        self._card_key = None
        self._cover = (None, b"")  # (cover entity state, bytes)

    async def cover_url(self, kind: str = "cover") -> str:
        try:
            ent, proxy = await self.printer.image_entity(kind)
        except HAError:
            return ""
        return f"/api/{proxy}/{ent}" if ent else ""

    async def run(self) -> None:
        while True:
            try:
                await self.tick()
            except asyncio.CancelledError:
                raise
            except Exception as e:  # noqa: BLE001 - a bad poll must not kill the loop
                log.warning("live state: %s", e)
            await asyncio.sleep(POLL)

    async def tick(self) -> None:
        info = await self.printer.info()
        st = info["state"]
        if st not in ACTIVE_STATES and st not in IDLE_STATES:
            return  # unavailable/unknown/offline blip (LAN MQTT drop): not the end of a print
        try:
            slots = await self.printer.slots()
        except HAError:
            slots = []
        if st == "prepare":
            info = dict(info, progress=0)  # sensors may still hold the previous print
        info["slots"] = slots
        await self._notify(info)
        await self._card(info)
        self._prev_state = st

    async def _send(self, payload: dict) -> bool:
        if not self.cfg.notify_service:
            return True
        try:
            await self.ha.call_service("notify", self.cfg.notify_service, payload)
            return True
        except HAError as e:
            log.warning("live notification failed: %s", e)
            return False

    async def _notify(self, info: dict) -> None:
        st = info["state"]
        if st in ACTIVE_STATES:
            key = (st, int(info.get("progress") or 0), bar_color(info.get("slots")))
            self._end = None
            if key == self._sent:
                return
            prev = self._sent if isinstance(self._sent, tuple) and len(self._sent) == 3 else None
            if (prev and (prev[0], prev[2]) == (key[0], key[2])
                    and (key[1] - prev[1] < STEP_PCT or time.monotonic() - self._sent_at < MIN_GAP)):
                return  # progress only: the countdown keeps running on the phone meanwhile
            if await self._send(live_payload(
                    info, await self.cover_url() if info.get("cover") else "", await self.notifier._click_path())):
                self._sent, self._sent_at = key, time.monotonic()
            return
        if self._prev_state in ACTIVE_STATES and st in ("finish", "failed"):
            self._end = st
        if self._sent is not None:  # failed clear is retried next poll: a sticky leftover cannot be swiped away
            if not await self._send({"message": "clear_notification", "data": {"tag": TAG}}):
                return
            self._sent = None
        if self._end:
            msg = tr("The print is finished") if self._end == "finish" else tr("The print failed")
            data = {"tag": f"{TAG}_end", "channel": "printhub", "clickAction": await self.notifier._click_path()}
            # last camera frame shows the finished part; cover image only when the printer has no camera
            image = await self.cover_url("camera") or (await self.cover_url() if info.get("cover") else "")
            if image:
                data["image"] = image
            if await self._send({"title": info.get("job") or info.get("name") or "PrintHub", "message": msg, "data": data}):
                self._end = None

    async def _card(self, info: dict) -> None:
        slots = info.get("slots") or []
        hum = info.get("humidity")
        active = info["state"] in ACTIVE_STATES
        key = (int(time.time() // (CAM_EVERY if active else CAM_EVERY_IDLE)), info["state"], int(info.get("progress") or 0), round((info.get("remaining_h") or 0) * 60),
               info.get("job"), info.get("cover"), info.get("layer"),
               tuple((s["color"], s["type"], s["empty"], s["active"]) for s in slots), hum)
        if key == self._card_key and self.card_path.exists():
            return
        cover = b""
        if info.get("cover"):
            if self._cover[0] != info["cover"]:
                try:
                    self._cover = (info["cover"], (await self.printer.image("cover"))[0])
                except HAError:
                    self._cover = (None, b"")
            cover = self._cover[1]
        try:
            cam = (await self.printer.image("camera"))[0]
        except HAError:
            cam = b""
        png = await asyncio.to_thread(render_card, info, slots, hum, cover, cam, clock(int(time.time())))
        self.card_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.card_path.with_suffix(".tmp")
        tmp.write_bytes(png)
        os.replace(tmp, self.card_path)
        self._card_key = key


# --- card ---------------------------------------------------------------------------------------

CAM_EVERY, CAM_EVERY_IDLE = 30, 300  # seconds between camera snapshots on the card (printing / idle)
W, H, K = 800, 400, 2.7  # layout units; drawn K× and downscaled to 1080×540 for antialiasing
BG, FG, DIM, TRACK, ACCENT = (22, 25, 30), (240, 242, 245), (150, 156, 165), (55, 60, 68), (0, 174, 66)
FONT_DIRS = ("/usr/share/fonts/dejavu", "/usr/share/fonts/truetype/dejavu")


def _font(size: float, bold: bool = False):
    from PIL import ImageFont
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, int(size * K))
    return ImageFont.load_default(int(size * K))


def _s(*v):
    return [int(x * K) for x in v]


def _hex(c: str):
    c = (c or "").lstrip("#")
    try:
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return 128, 128, 128


def _fit(draw, text: str, font, width: float) -> str:
    if draw.textlength(text, font=font) <= width * K:
        return text
    while text and draw.textlength(text + "…", font=font) > width * K:
        text = text[:-1]
    return text.rstrip() + "…"


def _paste_cover(img, cover: bytes, box, pad: float) -> bool:
    """Cover image cropped to the model and centred in box; False when it cannot be read."""
    from PIL import Image
    try:
        c = Image.open(io.BytesIO(cover)).convert("RGBA")
        c = c.crop(c.getchannel("A").getbbox() or (0, 0, c.width, c.height))  # covers are mostly empty
        side = min(box[2] - box[0], box[3] - box[1]) - int(pad * K)
        f = side / max(c.width, c.height)
        c = c.resize((max(1, int(c.width * f)), max(1, int(c.height * f))), Image.Resampling.LANCZOS)
        img.alpha_composite(c, (box[0] + (box[2] - box[0] - c.width) // 2, box[1] + (box[3] - box[1] - c.height) // 2))
        return True
    except Exception:  # noqa: BLE001 - broken image: caller keeps the plate
        return False


def _camera(cam: bytes, size: int):
    """Square centre crop of the camera snapshot, or None when missing or dark (chamber light off)."""
    from PIL import Image, ImageStat
    try:
        c = Image.open(io.BytesIO(cam)).convert("RGB")
    except Exception:  # noqa: BLE001
        return None
    if sum(ImageStat.Stat(c.resize((32, 18))).mean) / 3 < 18:
        return None
    side = min(c.width, c.height)
    c = c.crop(((c.width - side) // 2, (c.height - side) // 2, (c.width + side) // 2, (c.height + side) // 2))
    return c.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")


def render_card(info: dict, slots: list[dict], humidity, cover: bytes, camera: bytes = b"", shot: str = "") -> bytes:
    from PIL import Image, ImageDraw

    st = info.get("state") or "unknown"
    active = st in ACTIVE_STATES
    pct = int(info.get("progress") or 0) if active or st == "finish" else 0
    img = Image.new("RGBA", _s(W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(_s(0, 0, W, H), radius=int(36 * K), fill=BG)

    # left: camera snapshot with the cover as a badge, else the cover alone, else an empty plate
    box = _s(30, 30, 370, 370)
    cam = _camera(camera, box[2] - box[0]) if camera else None
    if cam:
        mask = Image.new("L", cam.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, cam.width - 1, cam.height - 1), radius=int(26 * K), fill=255)
        img.paste(cam, box[:2], mask)
        if shot:
            f = _font(13, True)
            tw = d.textlength(shot, font=f)
            d.rounded_rectangle((box[0] + int(12 * K), box[1] + int(12 * K), box[0] + int(28 * K) + tw, box[1] + int(36 * K)),
                                radius=int(12 * K), fill=(0, 0, 0, 150))
            d.text((box[0] + int(20 * K), box[1] + int(24 * K)), shot, font=f, fill=FG, anchor="lm")
        if cover:
            b = (box[0] + int(12 * K), box[3] - int(108 * K), box[0] + int(108 * K), box[3] - int(12 * K))
            d.rounded_rectangle(b, radius=int(16 * K), fill=(235, 237, 240), outline=BG, width=int(3 * K))
            _paste_cover(img, cover, b, 14)
    else:
        d.rounded_rectangle(box, radius=int(26 * K), fill=(235, 237, 240))
        if not (cover and _paste_cover(img, cover, box, 40)):
            d.text(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), "3D", font=_font(56, True), fill=(190, 194, 200), anchor="mm")

    x0 = 400
    title = info.get("job") if active or st == "finish" else None
    d.text(_s(x0, 34), _fit(d, title or info.get("name") or "PrintHub", _font(26, True), W - x0 - 30), font=_font(26, True), fill=FG)
    d.text(_s(x0, 72), tr(STATE_TEXT.get(st, st)).upper(), font=_font(15, True), fill=ACCENT if active else DIM)

    # progress ring (printing / finished); idle shows temperatures instead
    tx, y = x0 + 172, 118
    if not (active or st == "finish"):
        tx = x0
    ring = _s(x0, 110, x0 + 150, 260)
    w = int(14 * K)
    if tx != x0:
        d.ellipse(ring, outline=TRACK, width=w)
        if pct:
            d.arc(ring, start=-90, end=-90 + 360 * pct / 100, fill=ACCENT, width=w)
        cx, cy = (ring[0] + ring[2]) // 2, (ring[1] + ring[3]) // 2
        d.text((cx, cy), f"{pct} %", font=_font(34, True), fill=FG, anchor="mm")

    rows = []
    if active:
        rows.append((tr("Left"), fmt_duration((info.get("remaining_h") or 0) * 3600)))
        end = end_epoch(info.get("end"))
        if end:
            rows.append((tr("Done at"), clock(end)))
        if info.get("layers"):
            rows.append((tr("Layer"), f"{int(info.get('layer') or 0)} / {int(info['layers'])}"))
    elif st == "finish":
        rows.append((tr("Done at"), info.get("end") and clock(end_epoch(info["end"])) or "—"))
    else:
        for label, k in (("Nozzle", "nozzle"), ("Bed", "bed"), ("Chamber", "chamber")):
            if info.get(k) is not None:
                rows.append((tr(label), f"{info[k]:.0f} °C"))
    for label, val in rows[:3]:
        d.text(_s(tx, y), label, font=_font(14), fill=DIM)
        d.text(_s(tx, y + 17), val, font=_font(22, True), fill=FG)
        y += 48

    # AMS slots + humidity
    y0 = 300
    for i, s in enumerate(slots[:4]):
        cx = x0 + 22 + i * 62
        b = _s(cx - 20, y0, cx + 20, y0 + 40)
        if s.get("empty"):
            d.ellipse(b, outline=TRACK, width=int(3 * K))
        else:
            d.ellipse(b, fill=_hex(s.get("color")), outline=(90, 95, 104), width=int(2 * K))
        if s.get("active"):
            d.ellipse(_s(cx - 26, y0 - 6, cx + 26, y0 + 46), outline=ACCENT, width=int(4 * K))
        d.text(_s(cx, y0 + 58), (s.get("type") or "—")[:6], font=_font(12, True), fill=DIM, anchor="mm")
    try:
        h = f"{float(humidity):.0f} %"
    except (TypeError, ValueError):
        h = "—"
    d.text(_s(W - 34, y0 + 12), h, font=_font(22, True), fill=FG, anchor="rm")
    d.text(_s(W - 34, y0 + 40), tr("AMS humidity"), font=_font(12), fill=DIM, anchor="rm")

    out = io.BytesIO()
    img.resize((int(W * 1.35), int(H * 1.35)), Image.Resampling.LANCZOS).save(out, "PNG", optimize=True)
    return out.getvalue()
