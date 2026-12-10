"""aiohttp server: ingress-only (172.30.32.2), static web/ and the JSON API."""
import asyncio
import logging
import re
import tempfile
from pathlib import Path
from urllib.parse import unquote

import aiohttp
from aiohttp import web

from . import i18n, logsafe, settings, threemf, thumbs
from .ha_api import HA, HAError
from .i18n import tr
from .jobs import ApiError, Jobs
from .makerworld import describe
from .makerworld.client import MakerWorld, normalize_instance
from .makerworld.errors import MwError
from .live import Live
from .notify import EventHandlers, Notifier
from .printer import Printer, PrinterError
from .slicer import Slicer
from .store import AuthStore, JobStore

log = logging.getLogger("p2st.server")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_UPLOAD = 300 * 1024 * 1024

CFG = web.AppKey("cfg", settings.Settings)
SESSION = web.AppKey("session", aiohttp.ClientSession)
MW = web.AppKey("mw", MakerWorld)
JOBS = web.AppKey("jobs", Jobs)
HAK = web.AppKey("ha", HA)
PRINTER = web.AppKey("printer", Printer)
AUTH = web.AppKey("auth", AuthStore)
SLICER = web.AppKey("slicer", Slicer)
LISTENER = web.AppKey("listener", asyncio.Task)
LIVE = web.AppKey("live", asyncio.Task)


def jerr(status: int, message: str) -> web.Response:
    return web.json_response({"error": message}, status=status)


@web.middleware
async def guard(request: web.Request, handler):
    """Only the Supervisor ingress proxy may talk to us; all errors become {"error": text}."""
    if request.remote not in request.app[CFG].allowed_sources:
        return web.Response(status=403, text="Forbidden")
    i18n.use(request.headers.get("X-Lang"))  # the panel sends the HA user's language
    try:
        resp = await handler(request)
    except ApiError as e:
        return jerr(e.status, str(e))
    except MwError as e:
        return jerr(e.status, str(e))
    except thumbs.ThumbError as e:
        return jerr(e.status, str(e))
    except HAError as e:
        return jerr(502, str(e))
    except web.HTTPException as e:
        if e.status >= 400 and request.path.startswith("/api/"):
            return jerr(e.status, e.reason or tr("Bad request."))
        raise
    except asyncio.CancelledError:
        raise
    except Exception:  # noqa: BLE001
        log.exception("unhandled error in %s", request.path)
        return jerr(500, tr("Internal add-on error."))
    resp.headers.setdefault("Cache-Control", "no-store")
    return resp


async def body(request: web.Request) -> dict:
    try:
        data = await request.json()
    except ValueError:
        raise ApiError(400, tr("Invalid JSON in the request."))
    if not isinstance(data, dict):
        raise ApiError(400, tr("Invalid JSON in the request."))
    return data


def offset_of(request: web.Request) -> int:
    try:
        return max(0, int(request.query.get("offset", "0")))
    except ValueError:
        raise ApiError(400, tr("Invalid offset."))


def int_of(v, name: str, default: int | None = None) -> int:
    if v is None and default is not None:
        return default
    try:
        return int(v)
    except (TypeError, ValueError):
        raise ApiError(400, tr("Invalid value of {name}.", name=name))


# --- status and auth ---------------------------------------------------------------------------

async def status(request: web.Request) -> web.Response:
    app, cfg = request.app, request.app[CFG]
    try:
        slots = await app[PRINTER].slots()
    except HAError:
        slots = []
    auth = app[AUTH]
    return web.json_response({
        "printer": await app[PRINTER].info(),
        "slots": slots,
        "auth": {"logged_in": auth.logged_in, "user": auth.data.get("user") if auth.logged_in else None,
                 "since": auth.data.get("since") if auth.logged_in else None},
        "defaults": {"timelapse": cfg.default_timelapse, "bed_leveling": cfg.default_bed_leveling},
        "busy": app[JOBS].busy(),
    })


async def send_code(request: web.Request) -> web.Response:
    email = str((await body(request)).get("email") or "").strip()
    if not EMAIL_RE.match(email):
        raise ApiError(400, tr("Enter a valid e-mail."))
    await request.app[MW].send_code(email)
    return web.json_response({"ok": True})


async def login(request: web.Request) -> web.Response:
    data = await body(request)
    email = str(data.get("email") or "").strip()
    code, password = str(data.get("code") or "").strip(), str(data.get("password") or "")
    if not EMAIL_RE.match(email) or not (code or password):
        raise ApiError(400, tr("Enter the e-mail and the code from the e-mail."))
    mw = request.app[MW]
    user = await (mw.login_code(email, code) if code else mw.login_password(email, password))
    return web.json_response({"ok": True, "user": user})


async def logout(request: web.Request) -> web.Response:
    request.app[MW].logout()
    return web.json_response({"ok": True})


# --- MakerWorld ---------------------------------------------------------------------------------

async def mw_search(request: web.Request) -> web.Response:
    q = request.query.get("q", "").strip()
    if not q:
        raise ApiError(400, tr("Enter a search term."))
    return web.json_response(await request.app[MW].search(q, offset_of(request)))


def mw_list(name: str):
    async def handler(request: web.Request) -> web.Response:
        return web.json_response(await getattr(request.app[MW], name)(offset_of(request)))
    return handler


async def mw_resolve(request: web.Request) -> web.Response:
    url = str((await body(request)).get("url") or "")
    design_id, instance_id = await request.app[JOBS].resolve(url)
    return web.json_response({"design_id": design_id, "instance_id": instance_id})


async def mw_design(request: web.Request) -> web.Response:
    design_id = int_of(request.match_info["id"], "id")
    d = await request.app[MW].design(design_id)
    desc, translated = describe.description(d)
    lic = d.get("license")
    return web.json_response({
        "id": d.get("id", design_id),
        "title": str(d.get("title") or d.get("name") or ""),
        "thumb": d.get("cover") or d.get("coverUrl"),
        "license": (lic.get("name") if isinstance(lic, dict) else lic) or None,
        "url": f"https://makerworld.com/en/models/{design_id}",
        "instances": [normalize_instance(i, d) for i in d["instances"]],
        "description": desc,
        "translated": translated,
        "gallery": describe.gallery(d),
        "author": describe.author(d),
        "stats": {k: n for k, n in (("likes", d.get("likeCount")), ("downloads", d.get("downloadCount")),
                                    ("prints", d.get("printCount")), ("collects", d.get("collectionCount")))
                  if isinstance(n, int)},
        "tags": [str(t) for t in (d.get("tags") or []) if isinstance(t, (str, int))][:12],
        "liked": bool(d.get("hasLike")),
        "collected": bool(d.get("hasCollect")),
    })


async def mw_collections(request: web.Request) -> web.Response:
    return web.json_response({"items": await request.app[MW].collections(), "next_offset": None})


async def mw_collection(request: web.Request) -> web.Response:
    mw = request.app[MW]
    cid = int_of(request.match_info["id"], "id")
    res = await mw.collection(cid, offset_of(request))
    res["collection"] = next((c for c in await mw.collections() if c["id"] == cid), None)
    return web.json_response(res)


async def mw_like(request: web.Request) -> web.Response:
    design_id = int_of(request.match_info["id"], "id")
    on = (await body(request)).get("on")
    if not isinstance(on, bool):
        raise ApiError(400, tr("Missing on: true/false."))
    await request.app[MW].set_like(design_id, on)
    return web.json_response({"liked": on})


async def mw_design_collections(request: web.Request) -> web.Response:
    mw = request.app[MW]
    design_id = int_of(request.match_info["id"], "id")
    return web.json_response({"ids": await mw.design_collections(design_id), "collections": await mw.collections()})


async def mw_collect(request: web.Request) -> web.Response:
    design_id = int_of(request.match_info["id"], "id")
    b = await body(request)
    on = b.get("on")
    if not isinstance(on, bool):
        raise ApiError(400, tr("Missing on: true/false."))
    ids = await request.app[MW].set_collection(design_id, int_of(b.get("collection"), "collection"), on)
    return web.json_response({"ids": ids})


def image_response(data: bytes, ctype: str, cache: str) -> web.Response:
    return web.Response(body=data, content_type=ctype, headers={
        "Cache-Control": cache, "X-Content-Type-Options": "nosniff", "Content-Security-Policy": "default-src 'none'; sandbox"})


def printer_image(kind: str):
    async def handler(request: web.Request) -> web.Response:
        try:
            data, ctype = await request.app[PRINTER].image(kind)
        except HAError as e:
            raise ApiError(404, str(e)) from e
        return image_response(data, ctype, "no-store" if kind == "camera" else "private, max-age=300")
    return handler


async def printer_files(request: web.Request) -> web.Response:
    printer = request.app[PRINTER]
    try:
        files = await printer.files()
    except PrinterError as e:
        raise ApiError(502, str(e)) from e
    return web.json_response({"files": files, "source": "sdcard" if printer.sd_mode else "cache"})


async def printer_file_thumb(request: web.Request) -> web.Response:
    try:
        data, ctype = await request.app[PRINTER].file_image(request.query.get("path", ""))
    except PrinterError as e:
        raise ApiError(400, str(e)) from e
    except HAError as e:
        raise ApiError(404, str(e)) from e
    return image_response(data, ctype, "private, max-age=3600")


async def thumb(request: web.Request) -> web.Response:
    data, ctype = await thumbs.fetch(request.app[SESSION], request.app[CFG].thumbs_dir, request.query.get("u", ""),
                                     request.query.get("w", ""))
    return web.Response(body=data, content_type=ctype.split(";")[0],
                        headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff",
                                 "Content-Security-Policy": "default-src 'none'; sandbox"})


# --- jobs ---------------------------------------------------------------------------------------

async def jobs_create(request: web.Request) -> web.Response:
    jobs = request.app[JOBS]
    if request.content_type.startswith("multipart/"):
        reader = await request.multipart()
        plate, tmp, fname = 1, None, ""
        tdir = request.app[CFG].data_dir / "tmp"
        tdir.mkdir(parents=True, exist_ok=True)
        try:
            async for part in reader:
                if part.name == "plate":
                    plate = int_of((await part.text()).strip(), "plate", 1)
                elif part.name == "file":
                    fname = unquote(part.filename or "")
                    if Path(fname).suffix.lower() not in (".3mf", ".stl"):
                        raise ApiError(400, tr("Only 3MF and STL files are supported."))
                    fd, tmp = tempfile.mkstemp(dir=tdir)
                    size = 0
                    with open(fd, "wb") as f:
                        while chunk := await part.read_chunk(1 << 20):
                            size += len(chunk)
                            if size > MAX_UPLOAD:
                                raise ApiError(413, tr("The file is too large."))
                            f.write(chunk)
            if not tmp:
                raise ApiError(400, tr("Missing file."))
            job = jobs.create_from_file(fname, Path(tmp), plate)
            tmp = None
        finally:
            if tmp:
                Path(tmp).unlink(missing_ok=True)
        return web.json_response({"job_id": job["id"]})
    data = await body(request)
    if data.get("printer_file"):
        return web.json_response({"job_id": (await jobs.create_from_printer(str(data["printer_file"])))["id"]})
    design_id = int_of(data.get("design_id"), "design_id")
    instance_id = int_of(data["instance_id"], "instance_id") if data.get("instance_id") else None
    job = await jobs.create_from_design(design_id, instance_id, int_of(data.get("plate"), "plate", 1))
    return web.json_response({"job_id": job["id"]})


async def jobs_list(request: web.Request) -> web.Response:
    jobs = request.app[JOBS]
    items = sorted(jobs.jobs.values(), key=lambda j: j["created"], reverse=True)
    return web.json_response({"jobs": [jobs.public(j) for j in items]})


async def job_get(request: web.Request) -> web.Response:
    jobs = request.app[JOBS]
    return web.json_response(jobs.public(jobs.get(request.match_info["id"])))


def _job_plate(request: web.Request):
    jobs = request.app[JOBS]
    jid = jobs.get(request.match_info["id"])["id"]
    src = jobs._input(jid)
    if not src or src.suffix != ".3mf":
        raise ApiError(404, tr("Only 3MF files have plates."))
    return src, int_of(request.match_info["n"], "n")


async def job_plate_png(request: web.Request) -> web.Response:
    src, n = _job_plate(request)
    data = await asyncio.to_thread(threemf.plate_png, src, n)
    if not data:
        raise ApiError(404, tr("The plate has no preview."))
    return web.Response(body=data, content_type="image/png", headers={
        "Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'; sandbox"})


async def job_plate_info(request: web.Request) -> web.Response:
    src, n = _job_plate(request)
    return web.json_response({"plate": n, "objects": await asyncio.to_thread(threemf.plate_objects, src, n)})


async def job_preview(request: web.Request) -> web.StreamResponse:
    jobs = request.app[JOBS]
    jid = jobs.get(request.match_info["id"])["id"]
    path = jobs.job_dir(jid) / "preview.png"
    if not path.exists():
        raise ApiError(404, tr("Preview not available."))
    return web.FileResponse(path, headers={"Cache-Control": "no-cache"})


async def job_slice(request: web.Request) -> web.Response:
    jobs = request.app[JOBS]
    plate = int_of((await body(request)).get("plate"), "plate", 1)
    jobs.reslice(request.match_info["id"], plate)
    return web.json_response({"ok": True})


async def job_print(request: web.Request) -> web.Response:
    data = await body(request)
    await request.app[JOBS].print_job(
        request.match_info["id"], mapping=data.get("ams_mapping"),
        timelapse=data.get("timelapse"), bed_leveling=data.get("bed_leveling"))
    return web.json_response({"ok": True})


async def job_cancel(request: web.Request) -> web.Response:
    await request.app[JOBS].cancel(request.match_info["id"])
    return web.json_response({"ok": True})


async def job_delete(request: web.Request) -> web.Response:
    request.app[JOBS].delete(request.match_info["id"])
    return web.json_response({"ok": True})


# --- static -------------------------------------------------------------------------------------

async def index(request: web.Request) -> web.StreamResponse:
    f = request.app[CFG].web_dir / "index.html"
    if not f.is_file():
        return web.Response(status=404, text="Frontend not installed.")
    return web.FileResponse(f, headers={"Cache-Control": "no-cache"})


# --- app ----------------------------------------------------------------------------------------

def create_app(cfg: settings.Settings) -> web.Application:
    app = web.Application(middlewares=[guard], client_max_size=MAX_UPLOAD + (1 << 20))
    app[CFG] = cfg

    async def on_startup(app: web.Application) -> None:
        cfg.data_dir.mkdir(parents=True, exist_ok=True)
        session = aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar())
        app[SESSION] = session
        app[AUTH] = AuthStore(cfg.data_dir / "auth.json")
        app[MW] = MakerWorld(session, app[AUTH])
        app[SLICER] = Slicer(session, cfg.slicer_url)
        ha = app[HAK] = HA(session, cfg)
        app[PRINTER] = Printer(cfg, ha)
        notifier = Notifier(cfg, ha)
        jobs = app[JOBS] = Jobs(cfg, JobStore(cfg.data_dir / "jobs.db"), app[MW], app[SLICER], ha, app[PRINTER], notifier)
        thumbs.cleanup(cfg.thumbs_dir)
        cfg.jobs_dir.mkdir(parents=True, exist_ok=True)
        await jobs.start()
        if cfg.supervisor_token:
            events = EventHandlers(jobs, app[MW], notifier, ha, cfg.allowed_user_id)
            app[LISTENER] = asyncio.create_task(
                ha.listen(["mobile_app_notification_action", "mobile_app.share"], events.handle))
            try:
                i18n.set_lang((await ha.config()).get("language"))
            except HAError as e:
                log.warning("Home Assistant language unknown, using English: %s", e)
            app[LIVE] = asyncio.create_task(Live(cfg, ha, app[PRINTER], notifier, cfg.media_dir / "p2s" / "karta.png").run())
        else:
            log.warning("SUPERVISOR_TOKEN missing, Home Assistant event subscription is off")
        log.info("PrintHub %s listening on port %d", settings.VERSION, cfg.port)

    async def on_cleanup(app: web.Application) -> None:
        for k in (LISTENER, LIVE):
            if k in app:
                app[k].cancel()
        if JOBS in app:
            await app[JOBS].stop()
        if SESSION in app:
            await app[SESSION].close()

    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    r = app.router
    r.add_get("/", index)
    r.add_get("/api/status", status)
    r.add_post("/api/auth/send_code", send_code)
    r.add_post("/api/auth/login", login)
    r.add_post("/api/auth/logout", logout)
    r.add_get("/api/mw/search", mw_search)
    r.add_get("/api/mw/foryou", mw_list("foryou"))
    r.add_get("/api/mw/trending", mw_list("trending"))
    r.add_get("/api/mw/popular", mw_list("popular"))
    r.add_get("/api/mw/likes", mw_list("likes"))
    r.add_get("/api/mw/favorites", mw_list("favorites"))
    r.add_get("/api/mw/history", mw_list("history"))
    r.add_get("/api/mw/prints", mw_list("prints"))
    r.add_get("/api/mw/collections", mw_collections)
    r.add_get("/api/mw/collections/{id}", mw_collection)
    r.add_post("/api/mw/design/{id}/like", mw_like)
    r.add_get("/api/mw/design/{id}/collections", mw_design_collections)
    r.add_post("/api/mw/design/{id}/collect", mw_collect)
    r.add_post("/api/mw/resolve", mw_resolve)
    r.add_get("/api/mw/design/{id}", mw_design)
    r.add_post("/api/jobs", jobs_create)
    r.add_get("/api/jobs", jobs_list)
    r.add_get("/api/jobs/{id}", job_get)
    r.add_get("/api/jobs/{id}/preview.png", job_preview)
    r.add_get("/api/jobs/{id}/plates/{n}.png", job_plate_png)
    r.add_get("/api/jobs/{id}/plates/{n}", job_plate_info)
    r.add_post("/api/jobs/{id}/slice", job_slice)
    r.add_post("/api/jobs/{id}/print", job_print)
    r.add_post("/api/jobs/{id}/cancel", job_cancel)
    r.add_delete("/api/jobs/{id}", job_delete)
    r.add_get("/thumb", thumb)
    r.add_get("/api/printer/camera.jpg", printer_image("camera"))
    r.add_get("/api/printer/cover", printer_image("cover"))
    r.add_get("/api/printer/files", printer_files)
    r.add_get("/api/printer/file_thumb", printer_file_thumb)
    if cfg.web_dir.is_dir():
        r.add_static("/", cfg.web_dir, follow_symlinks=False)
    return app


def main() -> None:
    logsafe.install()
    cfg = settings.load()
    web.run_app(create_app(cfg), host="0.0.0.0", port=cfg.port, access_log=None, print=None)
