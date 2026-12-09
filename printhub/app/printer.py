"""Printer side: printer state, staging files into the ha-bambulab cache, upload and print start."""
import asyncio
import logging
import shutil
import time
import zipfile
from pathlib import Path

from . import threemf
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


class Printer:
    def __init__(self, cfg, ha: HA):
        self.cfg = cfg
        self.ha = ha
        self.reg = Registry(cfg, ha)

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
