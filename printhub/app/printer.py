"""Printer side: printer state, staging files into the ha-bambulab cache, upload and print start."""
import asyncio
import hashlib
import logging
import shutil
import time
import re
import zipfile
from pathlib import Path
from urllib.parse import quote

from . import sdcard, threemf
from .ams import load_slots
from .entities import PrinterEntities, Registry
from .ha_api import HA, HAError
from .i18n import tr

log = logging.getLogger("p2st.printer")

IDLE_STATES = ("idle", "finish", "failed")
ACTIVE_STATES = ("prepare", "running", "pause")
PRINT_FAILED = "The print failed on the printer."  # live.py announces it; the job notification is only cleared


class PrinterError(Exception):
    pass


def display_name(filename: str) -> str:
    """'537447-tuya_magnet01.gcode.3mf' -> 'tuya_magnet01' (size prefix and suffix of the ha-bambulab cache name removed)."""
    name = re.sub(r"(\.gcode)?\.3mf$", "", filename, flags=re.I)
    return re.sub(r"^\d+-", "", name) or filename


def cache_filename(path: str, serial: str) -> str | None:
    """File name when path is a file directly in this printer's ha-bambulab print cache, else None (traversal, other folders)."""
    prefix = f"{serial}/prints/cache/"
    name = path[len(prefix):] if path.startswith(prefix) else ""
    if not name or "/" in name or "\\" in name or ".." in name or not name.isprintable():
        return None
    return name


class Printer:
    def __init__(self, cfg, ha: HA):
        self.cfg = cfg
        self.ha = ha
        self.reg = Registry(cfg, ha)
        self._sd_index: dict[str, dict] = {}  # path -> listing entry of the last printer storage listing
        self._sd_fill = asyncio.Lock()  # one cache fill at a time, a second request finds the file ready

    @property
    def sd_mode(self) -> bool:
        """True when the printer storage is read over FTPS (host and access code set), else the ha-bambulab print history is used."""
        return bool(self.cfg.printer_host and self.cfg.printer_access_code)

    async def entities(self) -> PrinterEntities:
        """The printer and its entities from the HA registries (raises HAError/NoPrinter)."""
        return await self.reg.get()

    async def _get(self, entity_id: str):
        return await self.ha.get_state(entity_id) if entity_id else None

    async def state(self) -> str:
        st = await self._get((await self.entities()).get("sensor", "print_status"))
        return str((st or {}).get("state") or "unknown").lower()

    async def slots(self) -> list[dict]:
        return await load_slots(self.ha, await self.entities())

    # api/status field -> translation_key of the ha-bambulab sensor (printer device / first AMS)
    INFO_SENSORS = {
        "progress": "print_progress", "remaining_h": "remaining_time", "job": "subtask_name",
        "layer": "current_layer", "layers": "total_layers", "end": "end_time",
        "nozzle": "nozzle_temp", "nozzle_target": "target_nozzle_temp",
        "bed": "bed_temp", "bed_target": "target_bed_temp", "chamber": "chamber_temp",
        "speed": "speed_profile",
    }
    AMS_SENSORS = {"humidity": "humidity", "ams_temp": "ams_temp"}
    TEXT_FIELDS = ("job", "end", "speed")

    async def info(self) -> dict:
        """printer block of api/status; degrades to 'unavailable' when HA is not reachable."""
        try:
            pe = await self.entities()
            state = await self.state()
            fields = {n: pe.get("sensor", k) for n, k in self.INFO_SENSORS.items()}
            fields.update({n: pe.ams.get(k, "") for n, k in self.AMS_SENSORS.items()})
            names = list(fields)
            res = await asyncio.gather(*[self._get(fields[n]) for n in names],
                                       self._get(pe.get("image", "cover_image")), return_exceptions=True)
        except HAError:
            return {"state": "unavailable", "progress": None, "remaining_h": None}
        out = {"state": state, "name": pe.name}
        for n, st in zip(names, res):
            v = st.get("state") if isinstance(st, dict) else None
            if n in self.TEXT_FIELDS:
                out[n] = str(v) if v not in (None, "", "unknown", "unavailable") else None
            else:
                out[n] = _float(v)
        cover = res[-1]
        out["cover"] = str(cover.get("state")) if isinstance(cover, dict) and cover.get("state") not in (None, "unknown", "unavailable") else None
        return out

    async def image_entity(self, kind: str) -> tuple[str, str]:
        """(entity_id, proxy) of the camera or the cover image; entity_id '' when the printer has none."""
        pe = await self.entities()
        if kind == "camera":
            cam = pe.get("camera", "camera")
            return (cam, "camera_proxy") if cam else (pe.get("image", "p1p_camera"), "image_proxy")
        return pe.get("image", "cover_image"), "image_proxy"

    async def image(self, kind: str) -> tuple[bytes, str]:
        """Camera snapshot or the cover image of the current print, through the HA proxy."""
        ent, proxy = await self.image_entity(kind)
        if not ent:
            raise HAError(tr("Preview not available."), 404)
        return await self.ha.get_bytes(f"{proxy}/{ent}")

    async def device_id(self) -> str:
        return (await self.entities()).device_id

    async def _sd(self, coro):
        try:
            return await coro
        except sdcard.SdError as e:
            raise PrinterError(str(e)) from e

    async def _sd_entry(self, path: str) -> dict:
        if not self.sd_mode:
            raise PrinterError(tr("The printer address and access code are not set."))
        if not sdcard.valid_path(path):
            raise PrinterError(tr("Invalid file path."))
        if path not in self._sd_index:  # e.g. after a restart
            await self.files()
        if path not in self._sd_index:
            raise PrinterError(tr("The file is not on the printer storage."))
        return self._sd_index[path]

    def _sd_stem(self, e: dict) -> Path:
        key = hashlib.sha1(f"{e['path']}|{e['size']}|{e['modified']}".encode()).hexdigest()[:20]
        return self.cfg.sdcache_dir / key

    async def _sd_local(self, e: dict) -> Path:
        """The 3MF of a storage file in the local cache (downloaded when missing)."""
        local = self._sd_stem(e).with_suffix(".3mf")
        async with self._sd_fill:
            if not local.exists():
                local.parent.mkdir(parents=True, exist_ok=True)
                await self._sd(sdcard.download(self.cfg.printer_host, self.cfg.printer_access_code, e["path"], local))
                await asyncio.to_thread(sdcard.prune, local.parent)
        return local

    async def files(self) -> list[dict]:
        """Print files (newest first): path, name, size, modified, thumb (key of the thumbnail proxy or None).
        From the printer storage when host and access code are set, else cached by ha-bambulab."""
        if self.sd_mode:
            items = await self._sd(sdcard.list_files(self.cfg.printer_host, self.cfg.printer_access_code))
            self._sd_index = {i["path"]: i for i in items}
            return [{**i, "thumb": i["path"]} for i in items]
        serial = (await self.entities()).serial
        data = await self.ha.get_json(f"bambu_lab/print_history?serial={quote(serial)}")
        if not isinstance(data, dict):
            raise HAError(tr("The ha-bambulab integration does not list the printer files, update it."))
        out = []
        for f in data.get("files") or []:
            fname = cache_filename(str(f.get("path") or ""), serial)
            if not fname or not fname.lower().endswith(".3mf"):
                continue
            out.append({"path": f["path"], "name": display_name(fname), "size": f.get("size"), "modified": f.get("modified"),
                        "thumb": f.get("thumbnail_path") or None})
        return out

    async def file_image(self, path: str) -> tuple[bytes, str]:
        """Thumbnail of a print file: from the 3MF on the printer storage, or through the HA proxy (path must be in this printer's cache)."""
        if path.startswith("/"):
            e = await self._sd_entry(path)
            png = self._sd_stem(e).with_suffix(".png")
            if not png.exists():
                local = await self._sd_local(e)
                if not await asyncio.to_thread(sdcard.png_of, local, png):
                    raise HAError(tr("Preview not available."), 404)
            return png.read_bytes(), "image/png"
        if not cache_filename(path, (await self.entities()).serial):
            raise PrinterError(tr("Invalid file path."))
        return await self.ha.get_bytes(f"bambu_lab/file_cache/{quote(path)}")

    async def download(self, path: str, dest: Path) -> int:
        if path.startswith("/"):  # printer storage: copy from the local cache, downloaded over FTPS when missing
            local = await self._sd_local(await self._sd_entry(path))
            await asyncio.to_thread(shutil.copyfile, local, dest)
            return dest.stat().st_size
        if not cache_filename(path, (await self.entities()).serial):
            raise PrinterError(tr("Invalid file path."))
        return await self.ha.download(f"bambu_lab/file_cache/{quote(path)}", dest)

    def cache_dir(self, serial: str) -> Path:
        return self.cfg.media_dir / "ha-bambulab" / serial / "prints" / "cache"

    def stage(self, job_dir: Path, name: str, plate: int, serial: str) -> tuple[Path, int]:
        """Copy the sliced 3MF into the ha-bambulab cache with the sidecars of the Print History card."""
        cache = self.cache_dir(serial)
        cache.mkdir(parents=True, exist_ok=True)
        dest = cache / f"{name}.gcode.3mf"
        shutil.copyfile(job_dir / "out.3mf", dest)
        with zipfile.ZipFile(dest) as zf:
            names = zf.namelist()
            if "Metadata/slice_info.config" in names:
                (cache / f"{name}.gcode.slice_info.config").write_bytes(threemf.read_limited(zf, "Metadata/slice_info.config"))
            png = next((n for n in (f"Metadata/plate_{plate}.png", "Metadata/plate_1.png") if n in names), None)
            if png:
                (cache / f"{name}.gcode.png").write_bytes(threemf.read_limited(zf, png, threemf.MAX_PNG))
        return dest, dest.stat().st_size

    async def upload(self, filename: str, size: int) -> str:
        """ensure_cache_file (FTPS upload without starting a print). Returns the filepath for print_project_file."""
        serial = (await self.entities()).serial
        try:
            res = await self.ha.post("bambu_lab/ensure_cache_file", {
                "serial": serial,
                "cache_path": f"{serial}/prints/cache/{filename}",
                "expected_size": size,
            }, timeout=900)
        except HAError as e:
            raise PrinterError(tr(
                "Uploading the file to the printer failed. Check that the printer has storage inserted "
                "and that saving sent files to external storage is enabled.")) from e
        status = (res or {}).get("status") if isinstance(res, dict) else None
        if status == "use_legacy_path":
            return str(res.get("detail") or f"cache/{filename}")
        if status in ("uploaded", "present"):
            return f"cache/{filename}"
        raise PrinterError(tr("Uploading the file to the printer returned an unexpected answer ({status}).", status=status))

    async def start(self, filepath: str, plate: int, mapping: list[int], timelapse: bool, bed_leveling: bool) -> None:
        device = await self.device_id()
        await self.ha.call_service("bambu_lab", "print_project_file", {
            "device_id": device,
            "filepath": filepath,
            "plate": plate,
            "timelapse": bool(timelapse),
            "bed_leveling": bool(bed_leveling),
            "flow_cali": False,
            "vibration_cali": False,
            "layer_inspect": True,
            "use_ams": True,
            "ams_mapping": ",".join(str(int(x)) for x in mapping),
        })

    async def wait_started(self, timeout: float = 90) -> bool:
        """print_project_file reports nothing, so confirm via the print state sensor."""
        end = time.time() + timeout
        while time.time() < end:
            try:
                if await self.state() in ("prepare", "running"):
                    return True
            except HAError:
                pass
            await asyncio.sleep(2)
        return False


def _float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
