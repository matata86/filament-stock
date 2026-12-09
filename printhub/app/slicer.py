"""Client for the Bambu Studio API sidecar (POST /slice multipart)."""
import asyncio
import json
import logging
from pathlib import Path

import aiohttp

from .i18n import tr
from .logsafe import redact

log = logging.getLogger("p2st.slicer")

MACHINE = "Bambu Lab P2S 0.4 nozzle"
LAYERS = (0.08, 0.12, 0.16, 0.20, 0.24, 0.28)  # P2S process presets for the 0.4 nozzle
KNOWN_TYPES = {"PLA", "PETG", "ABS", "ASA", "TPU", "PC", "PA", "PVA", "HIPS"}
MAX_FILAMENT_STUBS = 16  # sidecar limit for filamentProfile
# Process keys taken from a foreign project (never speeds or accelerations: those belong to the other printer).
OVERRIDE_KEYS = ("wall_loops", "sparse_infill_density", "sparse_infill_pattern", "top_shell_layers",
                 "bottom_shell_layers", "enable_support", "support_type", "support_style",
                 "support_threshold_angle", "support_on_build_plate_only", "brim_type", "brim_width",
                 "seam_position", "ironing_type", "only_one_wall_top", "wall_generator",
                 "infill_wall_overlap", "elefant_foot_compensation")


class SlicerError(Exception):
    pass


def _stub(name: str, kind: str, **extra) -> dict:
    return {"name": name, "inherits": name, "from": "system", "type": kind, **extra}


def process_layer(layer) -> float:
    """Nearest P2S preset layer height to the project's value (0.20 when unreadable)."""
    try:
        v = float(layer[0] if isinstance(layer, list) else layer)
    except (TypeError, ValueError, IndexError):
        return 0.20
    return min(LAYERS, key=lambda x: abs(x - v))


def process_stub(layer=0.20, overrides: dict | None = None) -> dict:
    return _stub(f"{process_layer(layer):.2f}mm Standard @BBL P2S", "process", **(overrides or {}))


def filament_stub(ftype: str, color: str | None = None) -> dict:
    t = (ftype or "PLA").upper()
    name = f"Generic {t if t in KNOWN_TYPES else 'PLA'} @BBL P2S"
    return _stub(name, "filament", **({"filament_colour": [color]} if color else {}))


def default_profiles(ftype: str = "PLA", color: str | None = None) -> dict:
    """P2S stubs for a model without printer settings (STL): default layer, one filament."""
    return {"printer": _stub(MACHINE, "machine"), "process": process_stub(),
            "filaments": [filament_stub(ftype, color)]}


def project_profiles(settings: dict) -> tuple[dict, str]:
    """P2S stubs that carry over the author's process settings and filaments from a foreign project.

    Returns (profiles, warning text). Filament count = len(filament_type) of the project.
    """
    over = {k: settings[k] for k in OVERRIDE_KEYS if settings.get(k) not in (None, "", [])}
    types = settings.get("filament_type")
    types = types if isinstance(types, list) else [types] if types else []
    colours = settings.get("filament_colour")
    colours = colours if isinstance(colours, list) else []
    fils, unknown = [], []
    for i, t in enumerate((types or ["PLA"])[:MAX_FILAMENT_STUBS]):
        t = str(t or "PLA").upper()
        if t not in KNOWN_TYPES:
            unknown.append(t)
        col = colours[i] if i < len(colours) and isinstance(colours[i], str) and colours[i] else None
        fils.append(filament_stub(t, col))
    proc = process_stub(settings.get("layer_height"), over)
    layer = process_layer(settings.get("layer_height"))
    bits = [tr("layer {h:g} mm", h=layer)]
    if "wall_loops" in over:
        bits.append(tr("walls {n}", n=over["wall_loops"]))
    if "sparse_infill_density" in over:
        bits.append(tr("infill {v}", v=over["sparse_infill_density"]))
    src = str(settings.get("printer_model") or settings.get("printer_settings_id") or tr("another printer"))
    warn = tr("The profile is for {src}, re-sliced for the P2S (author's settings kept: {bits}).", src=src, bits=", ".join(bits))
    if unknown:
        warn += " " + tr("Unknown filament type ({types}), Generic PLA profile used.", types=", ".join(sorted(set(unknown))))
    return {"printer": _stub(MACHINE, "machine"), "process": proc, "filaments": fils}, warn


class Slicer:
    def __init__(self, session: aiohttp.ClientSession, base_url: str):
        self.s = session
        self.base = base_url.rstrip("/")

    async def healthy(self) -> bool:
        try:
            async with self.s.get(f"{self.base}/health", timeout=aiohttp.ClientTimeout(total=5)) as r:
                return r.status == 200
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return False

    async def slice(self, src: Path, plate: int, dest: Path, request_id: str,
                    filament_type: str = "PLA", filament_color: str | None = None, on_progress=None,
                    profiles: dict | None = None) -> dict:
        """Slice src into dest: with P2S stub profiles (STL always, 3MF when `profiles` is given), else as designed."""
        is_stl = src.suffix.lower() == ".stl"
        fd = aiohttp.FormData()
        fd.add_field("file", src.read_bytes(), filename=src.name,
                     content_type="model/stl" if is_stl else "model/3mf")
        fd.add_field("exportType", "3mf")
        fd.add_field("plate", str(plate))
        fd.add_field("requestId", request_id)
        if is_stl and profiles is None:
            profiles = default_profiles(filament_type, filament_color)
        if is_stl:
            fd.add_field("arrange", "1")  # booleans only when true
        if profiles:
            for field, stub in (("printerProfile", profiles["printer"]), ("presetProfile", profiles["process"]),
                                *(("filamentProfile", f) for f in profiles["filaments"])):
                fd.add_field(field, json.dumps(stub), filename=f"{field}.json", content_type="application/json")
        poller = asyncio.create_task(self._poll(request_id, on_progress)) if on_progress else None
        try:
            async with self.s.post(f"{self.base}/slice", data=fd,
                                   timeout=aiohttp.ClientTimeout(total=1500, sock_connect=15)) as r:
                body = await r.read()
                if r.status != 200:
                    msg = redact(body[:300].decode("utf-8", "replace")).strip()
                    raise SlicerError(tr("Slicing failed (HTTP {status}): {msg}", status=r.status, msg=msg))
                hdr = {k.lower(): v for k, v in r.headers.items()}
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise SlicerError(tr("The slicer is not reachable ({err}).", err=type(e).__name__)) from e
        finally:
            if poller:
                poller.cancel()
        if body[:2] != b"PK":
            raise SlicerError(tr("The slicer did not return a 3MF file."))
        dest.write_bytes(body)
        return {"time_s": _num(hdr.get("x-print-time-seconds")), "weight_g": _num(hdr.get("x-filament-used-g"))}

    async def _poll(self, request_id: str, cb) -> None:
        while True:
            await asyncio.sleep(2)
            try:
                async with self.s.get(f"{self.base}/slice/progress/{request_id}",
                                      timeout=aiohttp.ClientTimeout(total=5)) as r:
                    if r.status == 200:
                        pct = (await r.json(content_type=None)).get("total_percent")
                        if isinstance(pct, (int, float)):
                            cb(int(pct))
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, AttributeError):
                pass


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
