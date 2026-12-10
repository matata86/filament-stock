"""Job manager: state machine queued > downloading > slicing > ready > uploading > starting > printing > done."""
import asyncio
import logging
import secrets
import shutil
import time
import zipfile
from pathlib import Path

from . import ams, sdcard, threemf
from .ha_api import HAError
from .i18n import tr
from .makerworld.errors import MwError
from .makerworld.urls import parse_link, pick_p2s_instance
from .printer import ACTIVE_STATES, IDLE_STATES, PRINT_FAILED, PrinterError, cache_filename, display_name
from .slicer import SlicerError, project_profiles

log = logging.getLogger("p2st.jobs")

BUSY = ("downloading", "slicing", "uploading", "starting", "printing")
TERMINAL = ("done", "error", "cancelled")
NOTIFY_STATES = ("ready", "printing", "done", "error")
KEEP_JOBS = 30
KEEP_DAYS = 14


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class JobError(Exception):
    """User-facing pipeline failure."""


class Jobs:
    def __init__(self, cfg, store, mw, slicer, ha, printer, notifier):
        self.cfg, self.store, self.mw, self.slicer = cfg, store, mw, slicer
        self.ha, self.printer, self.notifier = ha, printer, notifier
        self.jobs: dict[str, dict] = {}
        self.tasks: dict[str, asyncio.Task] = {}
        self._bg: set = set()
        self._stopping = False
        self.sem = asyncio.Semaphore(1)  # one slice at a time (HA shares the host)

    # --- lifecycle -------------------------------------------------------------------------------

    async def start(self) -> None:
        for job in self.store.load_all():
            self.jobs[job["id"]] = job
        for job in list(self.jobs.values()):
            st = job["state"]
            if st in ("queued", "downloading", "slicing"):
                self._spawn(job["id"], self._pipeline(job["id"]))
            elif st in ("uploading", "starting"):
                self._set(job, "error", error=tr("Processing was interrupted by an add-on restart."))
            elif st == "printing":
                self._spawn(job["id"], self._watch(job["id"]))
        self.prune()

    async def stop(self) -> None:
        self._stopping = True  # shutdown must not turn unfinished jobs into "cancelled"; start() resumes them
        for t in list(self.tasks.values()) + list(self._bg):
            t.cancel()
        await asyncio.gather(*self.tasks.values(), *self._bg, return_exceptions=True)

    def _spawn(self, jid: str, coro) -> None:
        t = asyncio.create_task(coro)
        self.tasks[jid] = t
        t.add_done_callback(lambda _t: self.tasks.get(jid) is _t and self.tasks.pop(jid, None))

    # --- helpers ---------------------------------------------------------------------------------

    def public(self, job: dict) -> dict:
        return {k: v for k, v in job.items() if k != "_"}

    def get(self, jid: str) -> dict:
        job = self.jobs.get(jid)
        if not job:
            raise ApiError(404, tr("The job does not exist."))
        return job

    def job_dir(self, jid: str) -> Path:
        return self.cfg.jobs_dir / jid

    def busy(self) -> bool:
        return any(j["state"] in BUSY for j in self.jobs.values())

    def _set(self, job: dict, state: str, **kw) -> None:
        changed = job["state"] != state
        job.update(kw, state=state, updated=time.time())
        if state != "error" and "error" not in kw:
            job["error"] = None
        if self.jobs.get(job["id"]) is job:  # a deleted job must not be written back
            self.store.save(job)
        if changed and state in NOTIFY_STATES:
            t = asyncio.create_task(self.notifier.job_changed(dict(job)))
            self._bg.add(t)
            t.add_done_callback(self._bg.discard)

    def _new(self, title: str, source: str, plate: int, **kw) -> dict:
        jid = secrets.token_hex(4)
        job = {"id": jid, "state": "queued", "title": title, "source": source, "design_id": None,
               "instance_id": None, "plate": plate, "plates_count": None, "error": None,
               "created": time.time(), "updated": time.time(), "progress": None, "license": None,
               "result": None, "_": {"name": f"p2st-{jid}-{threemf.slugify(title)}", "slice_blocking": []}}
        job.update(kw)
        self.jobs[jid] = job
        self.store.save(job)
        self.prune()
        return job

    def prune(self) -> None:
        done = sorted((j for j in self.jobs.values() if j["state"] in TERMINAL), key=lambda j: j["created"])
        old = [j for j in done if time.time() - j["created"] > KEEP_DAYS * 86400]
        old += done[:max(0, len(done) - KEEP_JOBS)]
        for j in {j["id"]: j for j in old}.values():
            self._remove(j["id"])

    def _remove(self, jid: str) -> None:
        self.jobs.pop(jid, None)
        self.store.delete(jid)
        shutil.rmtree(self.job_dir(jid), ignore_errors=True)

    # --- creation --------------------------------------------------------------------------------

    async def resolve(self, url: str) -> tuple[int, int | None]:
        """Link to (design_id, instance_id|None); #profileId is mapped to the instance id."""
        try:
            design_id, profile_id = parse_link(url)
        except ValueError as e:
            raise ApiError(400, str(e)) from e
        instance_id = None
        if profile_id:
            try:
                for inst in (await self.mw.design(design_id)).get("instances", []):
                    if profile_id in (inst.get("profileId"), inst.get("id")):
                        instance_id = inst.get("id")
                        break
            except MwError as e:
                log.info("cannot match the profile from the link: %s", e)
        return design_id, instance_id

    async def create_from_design(self, design_id, instance_id, plate: int, source: str = "makerworld") -> dict:
        if not self.mw.auth.logged_in:
            raise ApiError(401, tr("You are not signed in to MakerWorld."))
        job = self._new(f"Model {design_id}", source, plate, design_id=design_id, instance_id=instance_id)
        self._spawn(job["id"], self._pipeline(job["id"]))
        return job

    def create_from_file(self, filename: str, data_path: Path, plate: int) -> dict:
        ext = Path(filename).suffix.lower()
        stem = Path(filename).stem[:80] or "model"
        job = self._new(stem, "upload", plate)
        d = self.job_dir(job["id"])
        d.mkdir(parents=True, exist_ok=True)
        shutil.move(str(data_path), d / f"in{ext}")
        self._spawn(job["id"], self._pipeline(job["id"]))
        return job

    async def create_from_printer(self, path: str) -> dict:
        """Job for a print file already on the printer (storage over FTPS, or the ha-bambulab cache); a sliced 3MF goes straight to ready."""
        if path.startswith("/"):
            if not self.printer.sd_mode or not sdcard.valid_path(path):
                raise ApiError(400, tr("Invalid file path."))
            job = self._new(display_name(path.rsplit("/", 1)[1])[:80], "printer", 1, printer_file=path, sd=True)
            self._spawn(job["id"], self._pipeline(job["id"]))
            return job
        fname = cache_filename(path, (await self.printer.entities()).serial)
        if not fname or not fname.lower().endswith(".3mf"):
            raise ApiError(400, tr("Invalid file path."))
        job = self._new(display_name(fname)[:80], "printer", 1, printer_file=path)
        self._spawn(job["id"], self._pipeline(job["id"]))
        return job

    # --- pipeline --------------------------------------------------------------------------------

    def _input(self, jid: str) -> Path | None:
        for ext in (".3mf", ".stl"):
            p = self.job_dir(jid) / f"in{ext}"
            if p.exists():
                return p
        return None

    async def _pipeline(self, jid: str) -> None:
        job = self.jobs[jid]
        try:
            if not self._input(jid):
                await self._download(job)
            await self._slice(job)
        except asyncio.CancelledError:
            if job["state"] not in TERMINAL and not self._stopping:
                self._set(job, "cancelled")
            raise
        except (JobError, MwError, SlicerError, HAError, PrinterError, ValueError, zipfile.BadZipFile) as e:
            log.warning("job %s: %s", jid, e)
            self._set(job, "error", error=str(e) or type(e).__name__)
        except Exception as e:  # noqa: BLE001
            log.exception("job %s failed", jid)
            self._set(job, "error", error=tr("Unexpected error ({err}).", err=type(e).__name__))

    async def _download(self, job: dict) -> None:
        self._set(job, "downloading")
        if job["source"] == "printer":
            dest = self.job_dir(job["id"]) / "in.3mf"
            dest.parent.mkdir(parents=True, exist_ok=True)
            await self.printer.download(job["printer_file"], dest)
            if not zipfile.is_zipfile(dest):
                dest.unlink(missing_ok=True)
                raise JobError(tr("The downloaded file is not a valid 3MF."))
            return
        design = await self.mw.design(job["design_id"])
        wanted = job["instance_id"]
        inst = next((i for i in design["instances"] if i.get("id") == wanted), None) if wanted else pick_p2s_instance(design)
        if not inst:
            raise JobError(tr("The model has no profile.") if not wanted else tr("The selected model profile does not exist."))
        title = str(design.get("title") or job["title"])
        job["_"]["name"] = f"p2st-{job['id']}-{threemf.slugify(title)}"
        lic = design.get("license")
        self._set(job, "downloading", title=title, instance_id=inst.get("id"),
                  license=(lic.get("name") if isinstance(lic, dict) else lic))
        url = await self.mw.download_url(inst["id"])
        dest = self.job_dir(job["id"]) / "in.3mf"
        await self.mw.download(url, dest)
        if not zipfile.is_zipfile(dest):
            dest.unlink(missing_ok=True)
            raise JobError(tr("The downloaded file is not a valid 3MF."))

    async def _slots(self) -> list:
        try:
            return await self.printer.slots()
        except HAError as e:
            log.warning("AMS slots not loaded: %s", e)
            return []

    async def _slice(self, job: dict) -> None:
        src = self._input(job["id"])
        is_stl = src.suffix == ".stl"
        plates = 1 if is_stl else await asyncio.to_thread(threemf.count_plates, src)
        plate = job["plate"]
        sliced = await asyncio.to_thread(threemf.sliced_plates, src) if job["source"] == "printer" else []
        if sliced and plate not in sliced:
            plate = sliced[0]
        if plate < 1 or plate > plates:
            raise JobError(tr("The model has only {plates} plates, plate {plate} does not exist.", plates=plates, plate=plate))
        out = self.job_dir(job["id"]) / "out.3mf"
        if sliced:  # a file from the printer is already sliced: no slicer, straight to the analysis
            await asyncio.to_thread(shutil.copyfile, src, out)
            await self._finish(job, out, plate, await self._slots(), {}, None, plates_count=plates)
            return
        self._set(job, "queued" if self.sem.locked() else "slicing", plates_count=plates, progress=None)
        slots = await self._slots()
        foreign = None if is_stl else await asyncio.to_thread(threemf.foreign_settings, src)
        profiles, reslice_warn = project_profiles(foreign) if foreign else (None, None)
        filled = [s for s in slots if not s["empty"]]
        pref = next((s for s in filled if s["active"]), filled[0] if filled else None)
        async with self.sem:
            self._set(job, "slicing", progress=0)
            out.unlink(missing_ok=True)
            inner = asyncio.create_task(self.slicer.slice(
                src, plate, out, request_id=f"p2st{job['id']}", filament_type=(pref or {}).get("type") or "PLA",
                filament_color=(pref or {}).get("color"), on_progress=lambda p: job.update(progress=p),
                profiles=profiles))
            try:
                hdr = await asyncio.shield(inner)
            except asyncio.CancelledError:
                # the sidecar keeps slicing after we are cancelled: hold the semaphore until it is done
                if self._stopping:
                    inner.cancel()
                await asyncio.wait({inner})
                if not inner.cancelled():
                    inner.exception()  # mark retrieved, the result is discarded
                raise
        await self._finish(job, out, plate, slots, hdr, reslice_warn)

    async def _finish(self, job: dict, out: Path, plate: int, slots: list, hdr: dict, reslice_warn, **kw) -> None:
        """Analyse a sliced 3MF (slicer output or pre-sliced file) and move the job to ready."""
        res = await asyncio.to_thread(threemf.analyse, out, plate)
        info, blocking = res["info"], list(res["blocking"])
        mapping, ams_block = (ams.auto_mapping(info["filaments"], slots) if slots else
                              ([-1] * max((f["id"] for f in info["filaments"]), default=0),
                               [tr("Could not load the AMS slots from Home Assistant.")]))
        if res["preview"]:
            (self.job_dir(job["id"]) / "preview.png").write_bytes(res["preview"])
        job["_"]["slice_blocking"] = blocking
        job["_"]["rev"] = secrets.token_hex(2)  # ties a notification's PRINT action to this result
        result = {
            "time_s": info["time_s"] or int(hdr.get("time_s") or 0),
            "weight_g": info["weight_g"] or round(hdr.get("weight_g") or 0, 2),
            "filaments": [{k: f[k] for k in ("id", "type", "color", "used_g")} for f in info["filaments"]],
            "mapping": mapping,
            "warnings": ([reslice_warn] if reslice_warn else []) + res["warnings"],
            "blocking": blocking + ams_block,
            "slice_blocking": blocking,  # cannot be fixed by choosing another AMS slot
        }
        self._set(job, "ready", result=result, progress=100, plate=plate, **kw)

    # --- user actions ----------------------------------------------------------------------------

    def reslice(self, jid: str, plate: int) -> dict:
        job = self.get(jid)
        if job["state"] not in ("ready", "error", "cancelled"):
            raise ApiError(409, tr("The job cannot be re-sliced now."))
        if not self._input(jid):
            raise ApiError(409, tr("The original file of the job is no longer available."))
        self._set(job, "queued", plate=plate, result=None, progress=None)
        self._spawn(jid, self._pipeline(jid))
        return job

    async def cancel(self, jid: str) -> dict:
        job = self.get(jid)
        st = job["state"]
        if st in ("uploading", "starting", "printing"):
            raise ApiError(409, tr("Stop a running print on the printer."))
        if st in TERMINAL:
            return job
        task = self.tasks.get(jid)
        self._set(job, "cancelled")
        if task:
            task.cancel()
        return job

    def delete(self, jid: str) -> None:
        job = self.get(jid)
        if job["state"] in BUSY:
            raise ApiError(409, tr("The job is running, cancel it first or wait until it ends."))
        task = self.tasks.pop(jid, None)  # queued job may still wait for the semaphore
        if task:
            task.cancel()
        self._remove(jid)

    async def print_job(self, jid: str, mapping=None, timelapse=None, bed_leveling=None, origin: str = "ui") -> None:
        job = self.get(jid)
        if job["state"] != "ready":
            raise ApiError(409, tr("The job is not ready to print."))
        if any(j["state"] in ("uploading", "starting", "printing") for j in self.jobs.values()):
            raise ApiError(409, tr("Another job is printing or being sent to the printer."))
        if job["_"].get("slice_blocking"):
            raise ApiError(409, job["_"]["slice_blocking"][0])
        try:
            pstate = await self.printer.state()
            slots = await self.printer.slots()
        except HAError as e:
            raise ApiError(502, str(e)) from e
        if pstate not in IDLE_STATES:
            raise ApiError(409, tr("The printer is not idle (state: {state}).", state=pstate))
        res = job["result"]
        mapping = res["mapping"] if mapping is None else mapping
        problems = ams.validate_mapping(mapping, res["filaments"], slots)
        if problems:
            raise ApiError(409, problems[0])
        # state may have changed while awaiting HA: re-check and claim atomically (idempotence by job state)
        if job["state"] != "ready" or any(j["state"] in ("uploading", "starting", "printing") for j in self.jobs.values()):
            raise ApiError(409, tr("The job is already being processed."))
        opts = {"mapping": [int(x) for x in mapping],
                "timelapse": self.cfg.default_timelapse if timelapse is None else bool(timelapse),
                "bed_leveling": self.cfg.default_bed_leveling if bed_leveling is None else bool(bed_leveling),
                "origin": origin}
        job["_"]["opts"] = opts
        self._set(job, "uploading")
        self._spawn(jid, self._do_print(jid))

    async def _do_print(self, jid: str) -> None:
        job = self.jobs[jid]
        opts = job["_"]["opts"]
        try:
            if job.get("sd"):  # the file is already on the printer storage: no staging, no upload
                if not sdcard.valid_path(job["printer_file"]):
                    raise JobError(tr("Invalid file path."))
                filepath = job["printer_file"][1:]
            elif job["source"] == "printer":  # the file is already in the ha-bambulab cache, upload only makes sure it is on the printer
                serial = (await self.printer.entities()).serial
                filename = cache_filename(job["printer_file"], serial)
                if not filename:
                    raise JobError(tr("Invalid file path."))
                filepath = await self.printer.upload(filename, self._input(jid).stat().st_size)
            else:
                name = job["_"]["name"]
                serial = (await self.printer.entities()).serial
                _, size = await asyncio.to_thread(self.printer.stage, self.job_dir(jid), name, job["plate"], serial)
                filepath = await self.printer.upload(f"{name}.gcode.3mf", size)
            self._set(job, "starting")
            pstate = await self.printer.state()  # the upload can take minutes; someone else may have started a print
            if pstate not in IDLE_STATES:
                raise JobError(tr("The printer started other work in the meantime (state: {state}), print not started.", state=pstate))
            await self.printer.start(filepath, job["plate"], opts["mapping"], opts["timelapse"], opts["bed_leveling"])
            if not await self.printer.wait_started(90):
                raise JobError(tr("The printer did not start the print within 90 s. Check the printer and the Home Assistant log."))
            self._set(job, "printing")
        except asyncio.CancelledError:
            raise
        except (JobError, PrinterError, HAError, OSError, ValueError, zipfile.BadZipFile) as e:
            log.warning("print of job %s: %s", jid, e)
            self._set(job, "error", error=str(e) or type(e).__name__)
            return
        except Exception as e:  # noqa: BLE001
            log.exception("print of job %s failed", jid)
            self._set(job, "error", error=tr("Unexpected error ({err}).", err=type(e).__name__))
            return
        await self._watch(jid)

    async def _watch(self, jid: str) -> None:
        """Follow the print until the printer reports finish/failed/idle."""
        job = self.jobs[jid]
        end = time.time() + 72 * 3600
        while time.time() < end:
            await asyncio.sleep(15)
            try:
                st = await self.printer.state()
            except HAError:
                continue
            if st in ACTIVE_STATES:
                continue
            if st == "finish":
                self._set(job, "done")
            elif st == "failed":
                self._set(job, "error", error=tr(PRINT_FAILED))
            elif st == "idle":
                self._set(job, "cancelled", error=None)
            else:
                continue
            return
        self._set(job, "error", error=tr("Print monitoring timed out."))
