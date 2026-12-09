"""Find the ha-bambulab printer and its entities in the HA registries.

Entity ids depend on the language HA had when the integration was set up (sensor.p2s_<serial>_print_progress in
English, a translated name in other languages), so entities are found by platform + translation_key + device instead.
"""
import re
import time
from dataclasses import dataclass, field

from .ha_api import HAError
from .i18n import tr

SOURCE = "bambu_lab"
STOCK = "filament_stock"
TTL = 600  # seconds: re-read the registries now and then (AMS added, integration reloaded)


class NoPrinter(HAError):
    """No (matching) ha-bambulab printer in Home Assistant."""


@dataclass
class PrinterEntities:
    serial: str
    device_id: str
    name: str = ""
    ents: dict = field(default_factory=dict)   # "domain.translation_key" -> entity_id (printer device)
    ams: dict = field(default_factory=dict)    # translation_key -> entity_id (first AMS)
    trays: list = field(default_factory=list)  # AMS slot 1..4 -> ha-bambulab tray entity ('' when missing)
    stock: list = field(default_factory=list)  # AMS slot 1..4 -> filament_stock slot entity ('' when missing)

    def get(self, domain: str, key: str) -> str:
        return self.ents.get(f"{domain}.{key}", "")


def _ident(dev: dict) -> str:
    return next((str(i[1]) for i in dev.get("identifiers") or [] if len(i) > 1 and i[0] == SOURCE), "")


def _ams_no(dev: dict) -> tuple[int, int]:
    """Sort key of an AMS device ('<printer>_AMS_1', '<printer>_AMS_HT_1'): plain AMS units first, by number."""
    m = re.search(r"AMS_(HT_)?(\d+)$", dev.get("name") or "")
    return (1 if m and m.group(1) else 0, int(m.group(2)) if m else 99)


def build(devices: list[dict], entities: list[dict], serial: str = "") -> PrinterEntities:
    """Pure: pick the printer (configured serial, else the first one) and map its entities."""
    live = [e for e in entities if not e.get("disabled_by")]
    by_dev: dict = {}
    for e in live:
        if e.get("platform") == SOURCE and e.get("device_id"):
            by_dev.setdefault(e["device_id"], []).append(e)
    printers = [d for d in devices if _ident(d) and not d.get("via_device_id")
                and any(e.get("translation_key") == "print_status" for e in by_dev.get(d["id"], []))]
    if serial:
        printers = [d for d in printers if _ident(d).lower() == serial.lower()]
    if not printers:
        raise NoPrinter(tr("No printer with serial {serial} found in ha-bambulab.", serial=serial) if serial
                        else tr("No ha-bambulab printer found in Home Assistant."))
    dev = printers[0]
    out = PrinterEntities(serial=_ident(dev), device_id=dev["id"], name=dev.get("name_by_user") or dev.get("name") or "")
    for e in by_dev.get(dev["id"], []):
        if e.get("translation_key"):
            out.ents.setdefault(f"{e['entity_id'].split('.')[0]}.{e['translation_key']}", e["entity_id"])

    units = sorted((d for d in devices if d.get("via_device_id") == dev["id"]
                    and any(e.get("translation_key") == "tray" for e in by_dev.get(d["id"], []))), key=_ams_no)
    out.trays, out.stock = [""] * 4, [""] * 4
    if units:
        unit = units[0]
        for e in by_dev[unit["id"]]:
            tk = e.get("translation_key")
            m = re.search(r"_tray_(\d+)$", e.get("unique_id") or "")
            if tk == "tray" and m and 1 <= int(m.group(1)) <= 4:
                out.trays[int(m.group(1)) - 1] = e["entity_id"]
            elif tk:
                out.ams.setdefault(tk, e["entity_id"])
        ht, no = _ams_no(unit)
        # ponytail: with two Filament Stock entries (two printers) the first one wins; the entry -> printer
        # link lives in the config entry data, which the WS API does not expose.
        for e in live if not ht else []:
            m = re.search(rf"_slot_ams_{1 if no == 99 else no}_tray_(\d+)$", e.get("unique_id") or "")
            if e.get("platform") == STOCK and m and 1 <= int(m.group(1)) <= 4 and not out.stock[int(m.group(1)) - 1]:
                out.stock[int(m.group(1)) - 1] = e["entity_id"]
    return out


class Registry:
    """Cached PrinterEntities read over the HA websocket."""

    def __init__(self, cfg, ha):
        self.cfg, self.ha = cfg, ha
        self._cached: PrinterEntities | None = None
        self._at = 0.0

    async def get(self) -> PrinterEntities:
        if self._cached and time.monotonic() - self._at < TTL:
            return self._cached
        try:
            devices = await self.ha.ws_call({"type": "config/device_registry/list"}) or []
            entities = await self.ha.ws_call({"type": "config/entity_registry/list"}) or []
            self._cached = build(devices, entities, self.cfg.printer_serial)
            self._at = time.monotonic()
        except HAError:
            if self._cached:  # HA restarting: keep the last good map
                return self._cached
            raise
        return self._cached
