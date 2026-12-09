"""Persistence: MakerWorld token in /data/auth.json (0600) and jobs in SQLite /data/jobs.db."""
import json
import os
import sqlite3
import threading
import time
from pathlib import Path


class AuthStore:
    """Holds the MakerWorld token. The password is never stored."""

    def __init__(self, path: Path):
        self.path = path
        self.data: dict = {}
        try:
            self.data = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            self.data = {}

    @property
    def token(self) -> str:
        return self.data.get("token") or ""

    @property
    def logged_in(self) -> bool:
        exp = self.data.get("expires")
        return bool(self.token) and not (exp and exp < time.time())

    def set(self, token: str, user: str, uid=None, expires=None) -> None:
        self.data = {"token": token, "user": user, "uid": uid, "since": int(time.time()), "expires": expires}
        self._write()

    def update(self, **kw) -> None:
        self.data.update(kw)
        self._write()

    def clear(self) -> None:
        self.data = {}
        try:
            self.path.unlink()
        except OSError:
            pass

    def _write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(self.data, f)
        os.replace(tmp, self.path)


class JobStore:
    """Jobs as JSON blobs, one row per job."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock, self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, created REAL, data TEXT NOT NULL)"
            )

    def load_all(self) -> list:
        with self.lock:
            rows = self.db.execute("SELECT data FROM jobs ORDER BY created").fetchall()
        return [json.loads(r[0]) for r in rows]

    def save(self, job: dict) -> None:
        with self.lock, self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO jobs (id, created, data) VALUES (?, ?, ?)",
                (job["id"], job["created"], json.dumps(job, ensure_ascii=False)),
            )

    def delete(self, job_id: str) -> None:
        with self.lock, self.db:
            self.db.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
