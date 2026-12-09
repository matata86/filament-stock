"""AMS slots from Home Assistant, scoring and mapping of sliced filaments to slots."""
import asyncio
import math
import re

from .i18n import tr
from .threemf import norm_color


def _truthy(v) -> bool:
    return v is True or str(v).lower() in ("true", "on", "1", "yes")


async def load_slots(ha, pe) -> list[dict]:
    """Four slots of the first AMS (PrinterEntities pe) with slot 1..4, type, color '#RRGGBB', name, remaining_g,
    filament_id, empty, active. remaining_g comes from the Filament Stock integration when it is installed."""
    async def get(entity_id):
        return await ha.get_state(entity_id) if entity_id else None

    states = await asyncio.gather(*[get(e) for e in pe.trays[:4]], *[get(e) for e in pe.stock[:4]],
                                  return_exceptions=True)
    errors = [s for s in states if isinstance(s, Exception)]
    if len(errors) == len(states):
        raise errors[0]
    slots = []
    for n in range(1, 5):
        st = states[n - 1]
        tray = states[n + 3]
        a = (st.get("attributes") if isinstance(st, dict) else None) or {}
        remaining = None  # tray sensor state = grams left in the spool (filament stock)
        if isinstance(tray, dict):
            try:
                v = float(tray.get("state"))
                remaining = round(v, 1) if math.isfinite(v) else None
            except (TypeError, ValueError):
                pass
        slots.append({
            "slot": n,
            "type": str(a.get("type") or ""),
            "color": norm_color(a.get("color") or ""),
            "name": str(a.get("name") or ""),
            "remaining_g": remaining,
            "filament_id": str(a.get("filament_id") or ""),
            "empty": _truthy(a.get("empty")) if isinstance(st, dict) else True,
            "active": _truthy(a.get("active")),
        })
    return slots


def _rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    try:
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return 128, 128, 128


def base_type(t: str) -> str:
    return re.split(r"[-+ _]", (t or "").upper().strip())[0]


def score(fil: dict, slot: dict) -> int:
    s = 0
    if fil.get("tray_info_idx") and fil["tray_info_idx"] == slot.get("filament_id"):
        s += 100
    if fil.get("type") and base_type(fil["type"]) == base_type(slot.get("type")):
        s += 10
    a, b = _rgb(fil.get("color", "")), _rgb(slot.get("color", ""))
    if sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5 < 40:
        s += 1
    return s


def type_problem(fil: dict, slot: dict) -> str | None:
    if fil.get("type") and slot.get("type") and base_type(fil["type"]) != base_type(slot["type"]):
        return tr("Filament {id} ({ftype}) does not match AMS slot {slot} ({stype}). Choose a slot with the same material.",
                  id=fil["id"], ftype=fil["type"], slot=slot["slot"], stype=slot["type"])
    return None


def auto_mapping(filaments: list[dict], slots: list[dict]) -> tuple[list[int], list[str]]:
    """Best slot (0-3) per filament id, -1 for unused ids. Returns (mapping, blocking texts)."""
    n = max((f["id"] for f in filaments), default=0)
    mapping = [-1] * n
    blocking = []
    free = [s for s in slots if not s["empty"]]
    if filaments and not free:
        return mapping, [tr("No AMS slot is loaded.")]
    taken = set()
    for f in sorted(filaments, key=lambda x: -x["used_g"]):
        pool = [s for s in free if s["slot"] not in taken] or free
        best = max(pool, key=lambda s: (score(f, s), -s["slot"]))
        mapping[f["id"] - 1] = best["slot"] - 1
        taken.add(best["slot"])
        p = type_problem(f, best)
        if p:
            blocking.append(p)
    return mapping, blocking


def validate_mapping(mapping, filaments: list[dict], slots: list[dict]) -> list[str]:
    """Blocking texts for a user-supplied mapping (empty list = OK)."""
    n = max((f["id"] for f in filaments), default=0)
    if not isinstance(mapping, list) or len(mapping) != n or not all(isinstance(x, int) and -1 <= x <= 3 for x in mapping):
        return [tr("The AMS mapping must have {n} values (slot 0-3, -1 = unused).", n=n)]
    by_slot = {s["slot"] - 1: s for s in slots}
    out = []
    for f in filaments:
        idx = mapping[f["id"] - 1]
        slot = by_slot.get(idx)
        if idx < 0 or slot is None:
            out.append(tr("Filament {id} has no AMS slot assigned.", id=f["id"]))
        elif slot["empty"]:
            out.append(tr("AMS slot {slot} is empty (filament {id}).", slot=slot["slot"], id=f["id"]))
        else:
            p = type_problem(f, slot)
            if p:
                out.append(p)
    return out
