"""Thumbnail proxy: whitelisted CDN hosts only, 24 h disk cache."""
import hashlib
import logging
import time
from pathlib import Path
from urllib.parse import urlparse

import aiohttp

from .makerworld.urls import host_allowed
from .i18n import tr
from .settings import USER_AGENT

log = logging.getLogger("p2st.thumbs")
TTL = 86400
MAX_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = ("image/png", "image/jpeg", "image/webp", "image/gif")  # no SVG: it can carry scripts


WIDTHS = {"s": 400, "l": 1200}
_MAGIC = ((b"\x89PNG", "image/png"), (b"\xff\xd8\xff", "image/jpeg"), (b"GIF8", "image/gif"))


def sniff(head: bytes) -> str | None:
    """The CDN serves some photos as application/octet-stream: trust the magic bytes instead."""
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    return next((t for m, t in _MAGIC if head.startswith(m)), None)


def sized(url: str, size: str) -> str:
    """Let the bblmw.com CDN (Aliyun OSS style) resize and convert: ~15 kB webp instead of a 4 MB photo."""
    p = urlparse(url)
    host = (p.hostname or "").lower()
    if size in WIDTHS and not p.query and (host == "bblmw.com" or host.endswith(".bblmw.com")):
        return f"{url}?x-oss-process=image/resize,w_{WIDTHS[size]}/format,webp"
    return url


class ThumbError(Exception):
    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


def cleanup(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for f in directory.iterdir():
        try:
            if time.time() - f.stat().st_mtime > TTL:
                f.unlink()
        except OSError:
            pass


async def fetch(session: aiohttp.ClientSession, directory: Path, url: str, size: str = "") -> tuple[bytes, str]:
    if not host_allowed(url):
        raise ThumbError(tr("Preview from a server that is not allowed."), 403)
    url = sized(url, size)
    key = hashlib.sha256(url.encode()).hexdigest()
    body_f, type_f = directory / key, directory / f"{key}.ct"
    try:
        if time.time() - body_f.stat().st_mtime < TTL:
            return body_f.read_bytes(), type_f.read_text()
    except OSError:
        pass
    try:
        async with session.get(url, headers={"User-Agent": USER_AGENT}, allow_redirects=False,
                               timeout=aiohttp.ClientTimeout(total=20)) as r:
            ctype = r.headers.get("Content-Type", "").split(";")[0].strip().lower()
            generic = ctype in ("application/octet-stream", "binary/octet-stream")  # S3 print covers: binary/…
            if r.status != 200 or (ctype not in IMAGE_TYPES and not generic):
                raise ThumbError(tr("Could not load the preview."), 502)
            chunks, total = [], 0
            async for chunk in r.content.iter_chunked(65536):
                total += len(chunk)
                if total > MAX_BYTES:
                    raise ThumbError(tr("The preview is too large."), 502)
                chunks.append(chunk)
            body = b"".join(chunks)
            ctype = sniff(body[:12]) if generic else ctype
            if not ctype:
                raise ThumbError(tr("Could not load the preview."), 502)
    except (aiohttp.ClientError, TimeoutError) as e:
        raise ThumbError(tr("Could not load the preview."), 502) from e
    directory.mkdir(parents=True, exist_ok=True)
    body_f.write_bytes(body)
    type_f.write_text(ctype)
    return body, ctype
