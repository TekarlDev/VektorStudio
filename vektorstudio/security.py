"""Security primitives for VektorStudio: CSRF/Origin, IP extraction, rate limiting, CSP."""

from __future__ import annotations

import math
import os
import re
import sqlite3
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from flask import Request, Response

JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]+")
_UNSAFE_STEM_RE = re.compile(r"[^\w.-]+", flags=re.UNICODE)

DEFAULT_CSP = (
    "default-src 'self'; "
    "img-src 'self' blob: data:; "
    "style-src 'self'; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

SVG_PREVIEW_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'"


def validate_job_id(job_id: str) -> bool:
    """Strictly validate that a job_id is a 32-char lowercase hex UUID."""
    return isinstance(job_id, str) and bool(JOB_ID_RE.fullmatch(job_id))


def same_origin_request(req: Request) -> bool:
    """Reject cross-site browser POST/DELETE requests (CSRF / drive-by CPU exhaustion)."""
    origin = req.headers.get("Origin")
    if origin:
        parsed = urlparse(origin)
        if parsed.scheme not in {"http", "https"}:
            return False
        if parsed.netloc.lower() != (req.host or "").lower():
            return False
        if req.scheme == "https" and parsed.scheme != "https":
            return False

    site = req.headers.get("Sec-Fetch-Site")
    if site and site not in {"same-origin", "none"}:
        return False

    return True


def get_client_ip(req: Request, trusted_proxies: int = 0) -> str:
    """Return the client IP, honoring X-Forwarded-For only when trusted_proxies > 0.

    If X-Forwarded-For has fewer hops than trusted_proxies, falls back to
    remote_addr so spoofed headers cannot bypass rate limiting.
    """
    if trusted_proxies > 0:
        xff = req.headers.get("X-Forwarded-For")
        if xff:
            hops = [part.strip() for part in xff.split(",") if part.strip()]
            if len(hops) >= trusted_proxies:
                return hops[-trusted_proxies]
    return req.remote_addr or "127.0.0.1"


def safe_stem(filename: str) -> str:
    """Sanitize an uploaded filename into a safe download stem.

    Prevents path traversal, control characters, hidden dot-files, and overly long names.
    """
    cleaned = _CONTROL_CHARS_RE.sub("", filename or "").replace("\\", "/")
    basename = Path(cleaned).name
    stem = Path(basename).stem if basename else ""
    stem = _UNSAFE_STEM_RE.sub("_", stem).strip("._")
    if len(stem) > 120:
        stem = stem[:120].rstrip("._")
    return stem or "vektor"


def apply_security_headers(response: Response, *, is_svg_preview: bool = False) -> Response:
    """Attach hardened security headers to every HTTP response."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        SVG_PREVIEW_CSP if is_svg_preview else DEFAULT_CSP
    )
    return response


class SQLiteRateLimiter:
    """Multi-worker-safe sliding-window rate limiter backed by SQLite (WAL mode)."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self._last_global_prune = 0.0
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            str(self.db_path),
            timeout=5.0,
            isolation_level=None,
        )
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rate_hits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bucket TEXT NOT NULL,
                    client_key TEXT NOT NULL,
                    ts REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_rate_hits_lookup
                ON rate_hits (bucket, client_key, ts)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_rate_hits_ts
                ON rate_hits (ts)
                """
            )
        try:
            os.chmod(self.db_path, 0o600)
        except OSError:
            pass

    def check(
        self,
        bucket: str,
        client_key: str,
        limit: int,
        window_seconds: int = 60,
    ) -> tuple[bool, int]:
        """Record a request if under the sliding-window limit.

        Returns `(allowed, retry_after_seconds)`.
        """
        if limit <= 0:
            return False, max(1, window_seconds)

        now = time.time()
        cutoff = now - window_seconds

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "DELETE FROM rate_hits WHERE bucket = ? AND client_key = ? AND ts <= ?",
                    (bucket, client_key, cutoff),
                )

                if now - self._last_global_prune > 60.0:
                    conn.execute(
                        "DELETE FROM rate_hits WHERE ts <= ?",
                        (now - max(window_seconds, 300),),
                    )
                    self._last_global_prune = now

                row = conn.execute(
                    "SELECT COUNT(*), MIN(ts) FROM rate_hits WHERE bucket = ? AND client_key = ?",
                    (bucket, client_key),
                ).fetchone()
                count = int(row[0]) if row else 0
                oldest_ts = float(row[1]) if row and row[1] is not None else now

                if count >= limit:
                    conn.execute("COMMIT")
                    retry_after = max(1, math.ceil((oldest_ts + window_seconds) - now))
                    return False, retry_after

                conn.execute(
                    "INSERT INTO rate_hits (bucket, client_key, ts) VALUES (?, ?, ?)",
                    (bucket, client_key, now),
                )
                conn.execute("COMMIT")
                return True, 0
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()
