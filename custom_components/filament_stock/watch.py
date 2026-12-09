"""State of the watch sensor (Garmin app): contract v1, built from ha-bambulab states. No Home Assistant imports.

The watch app reads the keys, types and null rules as they stand: change them only together with the
watch app and bump SCHEMA.
"""

from __future__ import annotations

from datetime import datetime, tzinfo

SCHEMA = 1
ACTIVE_STATES = ("prepare", "running", "pause")
IDLE_STATES = ("idle", "finish", "failed")
STATES = ACTIVE_STATES + IDLE_STATES
SHOWS_JOB = ACTIVE_STATES + ("finish", "failed")  # idle keeps the sensors of the previous print: not shown
SHOWS_PROGRESS = ACTIVE_STATES + ("finish",)

# (domain, ha-bambulab translation_key) of a printer entity -> role in the payload
ROLES = {
    ("sensor", "print_status"): "status",
    ("sensor", "print_progress"): "progress",
    ("sensor", "remaining_time"): "remaining",
    ("sensor", "end_time"): "end",
    ("sensor", "subtask_name"): "job",
    ("sensor", "current_layer"): "layer",
    ("sensor", "total_layers"): "layers",
    ("sensor", "nozzle_temp"): "nozzle",
    ("sensor", "bed_temp"): "bed",
    ("sensor", "chamber_temp"): "chamber",
    ("camera", "camera"): "cam",
    ("image", "p1p_camera"): "cam",  # P1/A1 series: the camera is an image entity
    ("image", "cover_image"): "cover",
    ("light", "chamber_light"): "light",
    ("button", "pause"): "pause",
    ("button", "resume"): "resume",
    ("button", "stop"): "stop",
}
MINUTES = {"s": 1 / 60, "min": 1, "h": 60, "d": 1440}
MISSING = ("", "unknown", "unavailable", "none")


def _int(v):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError, OverflowError):
        return None


def _value(states: dict, role: str):
    """State of a role, None when the entity is missing or has no value."""
    entity = states.get(role)
    v = entity[1] if entity else None
    return None if v is None or str(v).lower() in MISSING else v


def _minutes(states: dict) -> int | None:
    entity = states.get("remaining")
    value = _value(states, "remaining")
    unit = (entity[2] or {}).get("unit_of_measurement", "min") if entity else "min"
    try:
        return _int(float(value) * MINUTES.get(unit, 1))
    except (TypeError, ValueError):
        return None


def _clock(value, tz: tzinfo | None) -> str | None:
    try:
        return datetime.fromisoformat(str(value)).astimezone(tz).strftime("%H:%M")
    except (TypeError, ValueError):
        return None


def _proxy(states: dict, role: str) -> str:
    """Relative proxy path with the entity's current access token, '' when it has none."""
    entity = states.get(role)
    if not entity:
        return ""
    entity_id, _, attrs = entity
    token = (attrs or {}).get("access_token")
    proxy = "camera_proxy" if entity_id.startswith("camera.") else "image_proxy"
    return f"/api/{proxy}/{entity_id}?token={token}" if token else ""


def _slot_name(s: dict) -> str:
    typ, name = str(s.get("type") or "").strip(), str(s.get("name") or "").strip()
    if not name or typ.upper() in name.upper():
        text = name or typ
    else:
        text = f"{typ} {name}".strip()
    return text[:24].rstrip()


def _slots(slots: dict) -> list[dict]:
    """Slot number 1..4 -> tray sensor attributes of the first AMS."""
    out = []
    for n in range(1, 5):
        s = slots.get(n)
        if not s or s.get("empty"):
            out.append({"n": n, "c": "", "t": "", "a": bool(s and s.get("active"))})
            continue
        out.append({"n": n, "c": str(s.get("color") or "").lstrip("#")[:6].upper(), "t": _slot_name(s),
                    "a": bool(s.get("active"))})
    return out


def watch_payload(states: dict, slots: dict, humidity, now_epoch: int, tz: tzinfo | None = None) -> tuple[str, dict]:
    """(state, attributes) of the watch sensor.

    states: role (see ROLES) -> (entity_id, state, attributes); slots: 1..4 -> tray attributes;
    tz: time zone of the 'end' clock.
    """
    raw = str(_value(states, "status") or "").lower()
    st = raw if raw in STATES else "offline"
    prog = st in SHOWS_PROGRESS
    active = st in ACTIVE_STATES
    fresh = st != "prepare"  # while heating, layer/time sensors still hold the previous print
    pct = _int(_value(states, "progress")) if prog and fresh else (0 if st == "prepare" else None)
    job = str(_value(states, "job") or "").strip()[:40] if st in SHOWS_JOB else ""
    light = {"on": True, "off": False}.get(_value(states, "light"))
    attrs = {
        "v": SCHEMA,
        "pct": None if pct is None else max(0, min(100, pct)),
        "rem_min": _minutes(states) if active and fresh else None,
        "end": _clock(_value(states, "end"), tz) if active and fresh else None,
        "layer": _int(_value(states, "layer")) if prog and fresh else None,
        "layers": _int(_value(states, "layers")) if prog and fresh else None,
        "job": job or None,
        "nozzle": _int(_value(states, "nozzle")),
        "bed": _int(_value(states, "bed")),
        "chamber": _int(_value(states, "chamber")),
        "hum": _int(humidity),
        "slots": _slots(slots),
        "cam": _proxy(states, "cam") if st != "offline" else "",
        "cover": _proxy(states, "cover") if st != "offline" else "",
        "ents": {k: states[k][0] if states.get(k) else "" for k in ("pause", "resume", "stop", "light")},
        "light": light,
        "ts": int(now_epoch),
    }
    return st, attrs
