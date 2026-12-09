"""Self-check for the watch sensor payload (contract v1). Run: python3 tests/test_watch.py"""

import pathlib
import sys
from datetime import timezone

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "custom_components" / "filament_stock"))
from watch import watch_payload  # noqa: E402

KEYS = {"v", "pct", "rem_min", "end", "layer", "layers", "job", "nozzle", "bed", "chamber", "hum", "slots",
        "cam", "cover", "ents", "light", "ts"}
RUN = {
    "status": ("sensor.p_print_status", "running", {}),
    "progress": ("sensor.p_print_progress", "48.4", {}),
    "remaining": ("sensor.p_remaining_time", "1.1", {"unit_of_measurement": "h"}),
    "end": ("sensor.p_end_time", "2026-12-08T20:55:00+00:00", {}),
    "job": ("sensor.p_task_name", "Holder", {}),
    "layer": ("sensor.p_current_layer", "120", {}),
    "layers": ("sensor.p_total_layer_count", "250", {}),
    "nozzle": ("sensor.p_nozzle_temperature", "219.6", {}),
    "bed": ("sensor.p_bed_temperature", "60.0", {}),
    "chamber": ("sensor.p_chamber_temperature", "31.2", {}),
    "cam": ("camera.p_camera", "idle", {"access_token": "t"}),
    "cover": ("image.p_cover_image", "2026-12-08", {"access_token": "u"}),
    "light": ("light.p_chamber_light", "on", {}),
    "pause": ("button.p_pause", "unknown", {}),
    "resume": ("button.p_resume", "unknown", {}),
    "stop": ("button.p_stop", "unknown", {}),
}
TRAYS = {
    1: {"type": "PLA", "color": "#F98C36FF", "name": "Generic PLA", "empty": False, "active": True},
    2: {"type": "PETG", "color": "#FFFFFFFF", "name": "Smart Print PETG Professional Lab", "empty": False},
    3: {"type": "", "color": "#808080FF", "name": "", "empty": True},
}


def build(states=RUN, trays=TRAYS, hum: "str | None" = "19.6", now=1000):
    return watch_payload(states, trays, hum, now, timezone.utc)


def with_(**changes):
    out = dict(RUN)
    for role, value in changes.items():
        if value is None:
            out.pop(role, None)
        else:
            entity_id, _, attrs = RUN.get(role, (f"sensor.p_{role}", "", {}))
            out[role] = (entity_id, value, attrs)
    return out


def test_running():
    st, a = build()
    assert st == "running"
    assert set(a) == KEYS
    assert (a["v"], a["pct"], a["rem_min"], a["layer"], a["layers"]) == (1, 48, 66, 120, 250)
    assert a["end"] == "20:55"
    assert (a["job"], a["nozzle"], a["bed"], a["chamber"], a["hum"]) == ("Holder", 220, 60, 31, 20)
    assert a["cam"] == "/api/camera_proxy/camera.p_camera?token=t"
    assert a["cover"] == "/api/image_proxy/image.p_cover_image?token=u"
    assert (a["light"], a["ts"]) == (True, 1000)
    assert a["ents"] == {"pause": "button.p_pause", "resume": "button.p_resume", "stop": "button.p_stop",
                         "light": "light.p_chamber_light"}


def test_remaining_units():
    assert build(dict(RUN, remaining=("sensor.p_remaining_time", "90", {})))[1]["rem_min"] == 90  # no unit: min
    states = dict(RUN, remaining=("sensor.p_remaining_time", "5400", {"unit_of_measurement": "s"}))
    assert build(states)[1]["rem_min"] == 90


def test_slots():
    s = build()[1]["slots"]
    assert [x["n"] for x in s] == [1, 2, 3, 4]
    assert s[0] == {"n": 1, "c": "F98C36", "t": "Generic PLA", "a": True}
    assert len(s[1]["t"]) <= 24
    assert s[2] == {"n": 3, "c": "", "t": "", "a": False}  # empty
    assert s[3] == {"n": 4, "c": "", "t": "", "a": False}  # missing
    assert len(build(trays={})[1]["slots"]) == 4


def test_long_job_and_nulls():
    a = build(with_(job="x" * 80, remaining="unavailable", nozzle=None, layers="unknown"), hum=None)[1]
    assert len(a["job"]) == 40
    assert a["rem_min"] is None and a["nozzle"] is None and a["layers"] is None and a["hum"] is None
    assert set(a) == KEYS


def test_missing_entities():
    st, a = build({"status": RUN["status"]})
    assert st == "running" and set(a) == KEYS
    assert (a["cam"], a["cover"], a["light"]) == ("", "", None)
    assert a["ents"] == {"pause": "", "resume": "", "stop": "", "light": ""}
    assert build(with_(cam=None))[1]["cam"] == ""
    no_token = dict(RUN, cam=("camera.p_camera", "idle", {}))
    assert build(no_token)[1]["cam"] == ""
    p1 = dict(RUN, cam=("image.p_camera", "x", {"access_token": "k"}))  # P1/A1: the camera is an image
    assert build(p1)[1]["cam"] == "/api/image_proxy/image.p_camera?token=k"


def test_offline():
    for raw in ("unavailable", "unknown", "offline", "", "weird", None):
        states = with_(status=raw, progress="unavailable", remaining="unavailable", nozzle="unavailable",
                       light="unavailable", job="unavailable", end="unavailable", layer="unavailable")
        st, a = build(states, hum=None)
        assert st == "offline", raw
        assert set(a) == KEYS
        assert all(a[k] is None for k in ("pct", "rem_min", "end", "layer", "job", "nozzle", "hum", "light")), raw
        assert (a["cam"], a["cover"]) == ("", "")
    assert build({})[0] == "offline"


def test_prepare_nulls():
    st, a = build(with_(status="prepare"))
    assert st == "prepare"
    assert a["pct"] == 0  # sensors still hold the previous print
    assert (a["rem_min"], a["end"], a["layer"], a["layers"]) == (None,) * 4
    assert a["job"] == "Holder" and a["nozzle"] == 220


def test_idle_hides_previous_print():
    a = build(with_(status="idle"))[1]
    assert (a["pct"], a["rem_min"], a["end"], a["job"], a["layer"]) == (None,) * 5
    assert a["nozzle"] == 220  # temperatures stay
    st, f = build(with_(status="finish", progress="100"))
    assert (st, f["pct"], f["job"], f["rem_min"]) == ("finish", 100, "Holder", None)
    assert build(with_(status="failed"))[0] == "failed"
    assert build(with_(status="PAUSE"))[0] == "pause"


def test_pct_clamped():
    assert build(with_(progress="140"))[1]["pct"] == 100


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
