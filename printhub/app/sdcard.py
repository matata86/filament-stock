"""Printer storage (SD card) over implicit FTPS: port 990, user bblp, password = LAN access code.

Blocking ftplib runs in a thread; one session at a time (the printer allows few connections, ha-bambulab uses it too).
Also the small on-disk cache of downloaded 3MF files and their thumbnails.
"""
import asyncio
import contextlib
import ftplib
import logging
import re
import socket
import ssl
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import threemf
from .i18n import tr

log = logging.getLogger("p2st.sdcard")

PORT = 990
USER = "bblp"
FOLDERS = ("/", "/cache")
KEEP_3MF = 20
KEEP_BYTES = 300 << 20
KEEP_PNG = 200
_lock = asyncio.Lock()
_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
_LIST = re.compile(r"^-\S*\s+\d+\s+\S+\s+\S+\s+(\d+)\s+([A-Za-z]{3})\s+(\d{1,2})\s+(\d{4}|\d{1,2}:\d{2})\s(.+)$")


class SdError(Exception):
    pass


class _ImplicitFTPS(ftplib.FTP_TLS):
    def connect(self, host, port=PORT, timeout=15):
        self.host = host
        self.sock = socket.create_connection((host, port), timeout)
        self.af = self.sock.family
        self.sock = self.context.wrap_socket(self.sock, server_hostname=host)
        self.file = self.sock.makefile("r", encoding=self.encoding)
        self.welcome = self.getresp()
        return self.welcome

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(conn, server_hostname=self.host, session=self.sock.session)
        return conn, size


def valid_path(path: str) -> bool:
    """Trust boundary: only /<name> or /cache/<name>, a plain printable *.3mf file name."""
    if not isinstance(path, str) or not path.startswith("/"):
        return False
    name = path[len("/cache/"):] if path.startswith("/cache/") else path[1:]
    return bool(name) and not any(c in name for c in "/\\") and ".." not in name and name.isprintable() \
        and name.lower().endswith(".3mf")


def parse_list_line(line: str, now: datetime | None = None) -> dict | None:
    """One LIST line of a regular file to {name, size, modified: datetime}; None for directories and anything else."""
    m = _LIST.match(line.rstrip("\r\n"))
    if not m or m.group(2).lower() not in _MONTHS:
        return None
    size, mon, day, when, name = int(m.group(1)), _MONTHS[m.group(2).lower()], int(m.group(3)), m.group(4), m.group(5)
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)  # the printer lists UTC times
    try:
        if ":" in when:  # no year: this year, or last year when that would be in the future
            hh, mm = map(int, when.split(":"))
            mod = datetime(now.year, mon, day, hh, mm)
            if mod > now + timedelta(days=1):
                mod = mod.replace(year=now.year - 1)
        else:
            mod = datetime(int(when), mon, day)
    except ValueError:
        mod = now
    return {"name": name, "size": size, "modified": mod}


def _connect(host: str, code: str) -> _ImplicitFTPS:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # the printer certificate is self-signed
    ftp = _ImplicitFTPS(context=ctx)
    try:
        ftp.connect(host, PORT, 15)
        ftp.login(USER, code)
        ftp.prot_p()
        ftp.sock.settimeout(60)
    except BaseException:
        ftp.close()
        raise
    return ftp


def _close(ftp) -> None:
    with contextlib.suppress(Exception):
        ftp.quit()
    ftp.close()


def _list(host: str, code: str) -> list[dict]:
    from .printer import display_name  # lazy: printer imports this module
    ftp = _connect(host, code)
    try:
        found = []
        for folder in FOLDERS:
            lines: list[str] = []
            try:
                ftp.retrlines(f"LIST {folder}", lines.append)
            except ftplib.error_perm:
                if folder == "/":
                    raise
                continue  # no /cache folder yet
            prefix = folder.rstrip("/") + "/"
            for line in lines:
                e = parse_list_line(line)
                if e and valid_path(prefix + e["name"]):
                    found.append((e["modified"], {"path": prefix + e["name"], "name": display_name(e["name"]),
                                                  "size": e["size"], "modified": e["modified"].replace(tzinfo=timezone.utc).isoformat()}))
        found.sort(key=lambda x: x[0], reverse=True)
        return [f for _, f in found]
    finally:
        _close(ftp)


def _download(host: str, code: str, path: str, dest: Path) -> None:
    part = dest.with_name(dest.name + ".part")
    ftp = _connect(host, code)
    try:
        with part.open("wb") as fh, ftp.transfercmd(f"RETR {path}") as conn:
            while chunk := conn.recv(1 << 16):
                fh.write(chunk)
        ftp.voidresp()
        part.replace(dest)
    finally:
        part.unlink(missing_ok=True)
        _close(ftp)


async def _run(fn, *args):
    async with _lock:
        try:
            return await asyncio.to_thread(fn, *args)
        except (ftplib.Error, OSError, EOFError) as e:
            log.warning("printer storage: %s: %s", type(e).__name__, e)
            raise SdError(tr("Cannot read the printer storage: {err}", err=(str(e) or type(e).__name__)[:100])) from e


async def list_files(host: str, code: str) -> list[dict]:
    """*.3mf files in / and /cache, newest first: path, name, size, modified (ISO)."""
    return await _run(_list, host, code)


async def download(host: str, code: str, path: str, dest: Path) -> None:
    if not valid_path(path):
        raise SdError(tr("Invalid file path."))
    await _run(_download, host, code, path, dest)


# --- local cache (downloaded 3MF + thumbnail PNG, same stem) --------------------------------------------

def png_of(src: Path, dest: Path) -> bool:
    """Write the lowest Metadata/plate_N.png of a 3MF to dest; False when there is none."""
    with zipfile.ZipFile(src) as zf:
        pngs = sorted((int(m.group(1)), n) for n in zf.namelist() if (m := re.match(r"Metadata/plate_(\d+)\.png$", n)))
        if not pngs:
            return False
        dest.write_bytes(threemf.read_limited(zf, pngs[0][1], threemf.MAX_PNG))
    return True


def prune(folder: Path) -> None:
    """Newest 20 3MF files and at most ~300 MB (the newest always stays), newest 200 thumbnails."""
    total = 0
    by_age = lambda p: p.stat().st_mtime
    for i, p in enumerate(sorted(folder.glob("*.3mf"), key=by_age, reverse=True)):
        total += p.stat().st_size
        if i >= KEEP_3MF or (i and total > KEEP_BYTES):
            p.unlink(missing_ok=True)
    for p in sorted(folder.glob("*.png"), key=by_age, reverse=True)[KEEP_PNG:]:
        p.unlink(missing_ok=True)
