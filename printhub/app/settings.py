"""Runtime settings from /data/options.json and environment overrides."""
import json
import os
from dataclasses import dataclass
from pathlib import Path

VERSION = "0.6.2"
USER_AGENT = "p2s-ha-addon/0.1"  # identity towards MakerWorld, kept stable across releases


@dataclass
class Settings:
    data_dir: Path
    media_dir: Path
    web_dir: Path
    port: int
    allowed_sources: frozenset
    printer_serial: str  # '' = first ha-bambulab printer
    printer_host: str  # IP of the printer; with the access code it enables listing the printer storage over FTPS
    printer_access_code: str
    notify_service: str
    allowed_user_id: str
    slicer_url: str
    default_timelapse: bool
    default_bed_leveling: bool
    supervisor_token: str
    core_api: str
    core_ws: str
    supervisor_api: str

    @property
    def jobs_dir(self) -> Path:
        return self.data_dir / "jobs"

    @property
    def sdcache_dir(self) -> Path:
        return self.data_dir / "sdcache"

    @property
    def thumbs_dir(self) -> Path:
        return self.data_dir / "thumbs"


def load() -> Settings:
    data_dir = Path(os.environ.get("P2ST_DATA", "/data"))
    opts = {}
    try:
        opts = json.loads((data_dir / "options.json").read_text("utf-8"))
    except (OSError, ValueError):
        pass
    notify = str(opts.get("notify_service") or "").strip()
    if notify.startswith("notify."):
        notify = notify[len("notify."):]
    src = os.environ.get("P2ST_ALLOWED_SOURCES", "172.30.32.2")
    return Settings(
        data_dir=data_dir,
        media_dir=Path(os.environ.get("P2ST_MEDIA", "/media")),
        web_dir=Path(os.environ.get("P2ST_WEB") or Path(__file__).resolve().parent.parent / "web"),
        port=int(os.environ.get("P2ST_PORT", "8099")),
        allowed_sources=frozenset(s.strip() for s in src.split(",") if s.strip()),
        printer_serial=str(opts.get("printer_serial") or "").strip(),
        printer_host=str(opts.get("printer_host") or "").strip(),
        printer_access_code=str(opts.get("printer_access_code") or "").strip(),
        notify_service=notify,
        allowed_user_id=str(opts.get("allowed_user_id") or "").strip(),
        slicer_url=str(opts.get("slicer_url") or "http://b6031654-bambu-studio-api:3000").rstrip("/"),
        default_timelapse=bool(opts.get("default_timelapse", False)),
        default_bed_leveling=bool(opts.get("default_bed_leveling", True)),
        supervisor_token=os.environ.get("SUPERVISOR_TOKEN", ""),
        core_api=os.environ.get("P2ST_CORE_API", "http://supervisor/core/api"),
        core_ws=os.environ.get("P2ST_CORE_WS", "ws://supervisor/core/websocket"),
        supervisor_api=os.environ.get("P2ST_SUPERVISOR_API", "http://supervisor"),
    )
