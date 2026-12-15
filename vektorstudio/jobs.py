"""Multi-worker-safe job storage backed by SQLite (WAL mode) and private 0700 directories."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vektorstudio.security import validate_job_id

BW_FORMATS: tuple[str, ...] = ("svg", "pdf", "eps", "ps", "dxf")
COLOR_FORMATS: tuple[str, ...] = ("svg",)


def allowed_formats_for_mode(mode: str) -> tuple[str, ...]:
    return COLOR_FORMATS if mode == "color" else BW_FORMATS


@dataclass
class JobRecord:
    """Metadata for a single vectorization job."""

    id: str
    mode: str
    dir: Path
    created: float
    name: str
    settings: dict[str, Any]
    width: int
    height: int
    input_width: int
    input_height: int
    content_width: float
    content_height: float
    resized: bool
    paths: int
    svg_bytes: int

    @property
    def formats(self) -> list[str]:
        return list(allowed_formats_for_mode(self.mode))


class JobStore:
    """SQLite-backed job registry safe across multiple WSGI workers/threads."""

    def __init__(
        self,
        job_root: Path,
        *,
        ttl_seconds: int = 1800,
        max_jobs: int = 100,
        max_job_root_bytes: int = 2048 * 1024 * 1024,
    ) -> None:
        self.job_root = job_root.resolve()
        self.ttl_seconds = ttl_seconds
        self.max_jobs = max_jobs
        self.max_job_root_bytes = max_job_root_bytes
        self._lock = threading.Lock()
        self.job_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(self.job_root, 0o700)
        except OSError:
            pass
        self.tmp_dir = self.job_root / ".tmp"
        self.tmp_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(self.tmp_dir, 0o700)
        except OSError:
            pass
        self.db_path = self.job_root / ".jobs.sqlite3"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            str(self.db_path),
            timeout=5.0,
            isolation_level=None,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    created REAL NOT NULL,
                    name TEXT NOT NULL,
                    settings_json TEXT NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    input_width INTEGER NOT NULL,
                    input_height INTEGER NOT NULL,
                    content_width REAL NOT NULL,
                    content_height REAL NOT NULL,
                    resized INTEGER NOT NULL,
                    paths INTEGER NOT NULL,
                    svg_bytes INTEGER NOT NULL,
                    active_count INTEGER NOT NULL DEFAULT 0,
                    lease_until REAL NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_jobs_created
                ON jobs (created)
                """
            )
        try:
            os.chmod(self.db_path, 0o600)
        except OSError:
            pass

    def resolve_job_dir(self, job_id: str) -> Path:
        """Resolve a job directory and enforce strict containment inside job_root."""
        if not validate_job_id(job_id):
            raise ValueError("Invalid job_id")
        candidate = (self.job_root / job_id).resolve()
        if candidate.parent != self.job_root:
            raise ValueError("Job path escapes job_root")
        return candidate

    def allocate_job_dir(self) -> tuple[str, Path]:
        """Allocate a fresh UUID job ID and create its private 0700 directory."""
        job_id = uuid.uuid4().hex
        job_dir = self.resolve_job_dir(job_id)
        job_dir.mkdir(mode=0o700, exist_ok=False)
        return job_id, job_dir

    def _row_to_record(self, row: sqlite3.Row) -> JobRecord:
        job_id = str(row["id"])
        return JobRecord(
            id=job_id,
            mode=str(row["mode"]),
            dir=self.resolve_job_dir(job_id),
            created=float(row["created"]),
            name=str(row["name"]),
            settings=json.loads(str(row["settings_json"])),
            width=int(row["width"]),
            height=int(row["height"]),
            input_width=int(row["input_width"]),
            input_height=int(row["input_height"]),
            content_width=float(row["content_width"]),
            content_height=float(row["content_height"]),
            resized=bool(row["resized"]),
            paths=int(row["paths"]),
            svg_bytes=int(row["svg_bytes"]),
        )

    def create_job(self, record: JobRecord) -> None:
        self.resolve_job_dir(record.id)
        settings_json = json.dumps(record.settings, separators=(",", ":"))
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    """
                    INSERT INTO jobs (
                        id, mode, created, name, settings_json,
                        width, height, input_width, input_height,
                        content_width, content_height, resized,
                        paths, svg_bytes, active_count, lease_until
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
                    """,
                    (
                        record.id,
                        record.mode,
                        record.created,
                        record.name,
                        settings_json,
                        record.width,
                        record.height,
                        record.input_width,
                        record.input_height,
                        record.content_width,
                        record.content_height,
                        1 if record.resized else 0,
                        record.paths,
                        record.svg_bytes,
                    ),
                )
                conn.execute("COMMIT")
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

    def get_job(self, job_id: str) -> JobRecord | None:
        if not validate_job_id(job_id):
            return None
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
                if row is None:
                    return None
                return self._row_to_record(row)
            finally:
                conn.close()

    def acquire_job(self, job_id: str, lease_seconds: int = 300) -> JobRecord | None:
        """Atomically look up a job and increment its active lease count."""
        if not validate_job_id(job_id):
            return None
        now = time.time()
        lease_until = now + lease_seconds
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
                if row is None:
                    conn.execute("COMMIT")
                    return None
                if now - float(row["created"]) > self.ttl_seconds:
                    conn.execute("COMMIT")
                    return None
                conn.execute(
                    """
                    UPDATE jobs
                    SET active_count = active_count + 1,
                        lease_until = MAX(lease_until, ?)
                    WHERE id = ?
                    """,
                    (lease_until, job_id),
                )
                conn.execute("COMMIT")
                return self._row_to_record(row)
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

    def acquire_many(
        self,
        job_ids: list[str],
        lease_seconds: int = 300,
    ) -> tuple[list[JobRecord] | None, list[str]]:
        """Atomically validate and acquire multiple jobs for batch export.

        Returns `(records, [])` on success, or `(None, problem_ids)` if any
        requested job is invalid, unknown, or expired.
        """
        invalid = [jid for jid in job_ids if not validate_job_id(jid)]
        if invalid:
            return None, invalid

        now = time.time()
        lease_until = now + lease_seconds
        placeholders = ",".join("?" for _ in job_ids)

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                rows = conn.execute(
                    f"SELECT * FROM jobs WHERE id IN ({placeholders})",
                    job_ids,
                ).fetchall()
                by_id = {str(r["id"]): r for r in rows}
                problem = [
                    jid
                    for jid in job_ids
                    if jid not in by_id or now - float(by_id[jid]["created"]) > self.ttl_seconds
                ]
                if problem:
                    conn.execute("COMMIT")
                    return None, problem

                for jid in job_ids:
                    conn.execute(
                        """
                        UPDATE jobs
                        SET active_count = active_count + 1,
                            lease_until = MAX(lease_until, ?)
                        WHERE id = ?
                        """,
                        (lease_until, jid),
                    )
                conn.execute("COMMIT")
                return [self._row_to_record(by_id[jid]) for jid in job_ids], []
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

    def release_job(self, job_id: str) -> None:
        if not validate_job_id(job_id):
            return
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    """
                    UPDATE jobs
                    SET active_count = CASE WHEN active_count > 0 THEN active_count - 1 ELSE 0 END,
                        lease_until = CASE WHEN active_count <= 1 THEN 0 ELSE lease_until END
                    WHERE id = ?
                    """,
                    (job_id,),
                )
                conn.execute("COMMIT")
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

    def delete_job(self, job_id: str) -> bool:
        """Delete a job if inactive.

        Returns True if the job existed (even if still actively streaming, in which
        case it is left to TTL expiration). Returns False if not found.
        """
        if not validate_job_id(job_id):
            return False
        now = time.time()
        should_remove_dir = False
        existed = False

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT active_count, lease_until FROM jobs WHERE id = ?",
                    (job_id,),
                ).fetchone()
                if row is None:
                    conn.execute("COMMIT")
                    return False
                existed = True
                is_active = int(row["active_count"]) > 0 and float(row["lease_until"]) > now
                if not is_active:
                    conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
                    should_remove_dir = True
                conn.execute("COMMIT")
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

        if should_remove_dir:
            try:
                shutil.rmtree(self.resolve_job_dir(job_id), ignore_errors=True)
            except ValueError:
                pass
        return existed

    def cleanup_expired(self) -> int:
        """Remove expired inactive jobs, orphan job dirs, and stale temp files."""
        now = time.time()
        cutoff = now - self.ttl_seconds
        removed_ids: list[str] = []
        known_ids: set[str] = set()

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                expired_rows = conn.execute(
                    """
                    SELECT id FROM jobs
                    WHERE created < ? AND (active_count <= 0 OR lease_until < ?)
                    """,
                    (cutoff, now),
                ).fetchall()
                removed_ids = [str(r["id"]) for r in expired_rows]
                if removed_ids:
                    placeholders = ",".join("?" for _ in removed_ids)
                    conn.execute(f"DELETE FROM jobs WHERE id IN ({placeholders})", removed_ids)
                remaining_rows = conn.execute("SELECT id FROM jobs").fetchall()
                known_ids = {str(r["id"]) for r in remaining_rows}
                conn.execute("COMMIT")
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

        for jid in removed_ids:
            try:
                shutil.rmtree(self.resolve_job_dir(jid), ignore_errors=True)
            except ValueError:
                pass

        # Sweep orphan directories inside job_root left behind by a crash
        try:
            for entry in self.job_root.iterdir():
                if not entry.is_dir() or not validate_job_id(entry.name):
                    continue
                if entry.name in known_ids:
                    continue
                try:
                    if now - entry.stat().st_mtime > self.ttl_seconds:
                        shutil.rmtree(entry, ignore_errors=True)
                except OSError:
                    pass
        except OSError:
            pass

        # Sweep stale temporary files inside private job_root/.tmp
        try:
            if self.tmp_dir.is_dir():
                for entry in self.tmp_dir.iterdir():
                    try:
                        if now - entry.stat().st_mtime > self.ttl_seconds:
                            if entry.is_dir():
                                shutil.rmtree(entry, ignore_errors=True)
                            else:
                                entry.unlink(missing_ok=True)
                    except OSError:
                        pass
        except OSError:
            pass

        return len(removed_ids)

    def _dir_size(self, path: Path) -> int:
        total = 0
        try:
            for root, _dirs, files in os.walk(path):
                for fname in files:
                    try:
                        total += (Path(root) / fname).stat().st_size
                    except OSError:
                        pass
        except OSError:
            pass
        return total

    def prune_overflow(self) -> int:
        """Keep at most max_jobs entries and stay within max_job_root_bytes."""
        now = time.time()
        removed_ids: list[str] = []

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                total_row = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()
                total = int(total_row[0]) if total_row else 0
                overflow = total - self.max_jobs
                if overflow > 0:
                    rows = conn.execute(
                        """
                        SELECT id FROM jobs
                        WHERE active_count <= 0 OR lease_until < ?
                        ORDER BY created ASC
                        LIMIT ?
                        """,
                        (now, overflow),
                    ).fetchall()
                    removed_ids = [str(r["id"]) for r in rows]
                    if removed_ids:
                        placeholders = ",".join("?" for _ in removed_ids)
                        conn.execute(
                            f"DELETE FROM jobs WHERE id IN ({placeholders})",
                            removed_ids,
                        )
                conn.execute("COMMIT")
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

        for jid in removed_ids:
            try:
                shutil.rmtree(self.resolve_job_dir(jid), ignore_errors=True)
            except ValueError:
                pass

        # Enforce total disk quota for job_root by evicting oldest inactive jobs
        if self.max_job_root_bytes > 0:
            used_bytes = self._dir_size(self.job_root)
            if used_bytes > self.max_job_root_bytes:
                extra_removed: list[str] = []
                with self._lock:
                    conn = self._connect()
                    try:
                        conn.execute("BEGIN IMMEDIATE")
                        candidates = conn.execute(
                            """
                            SELECT id FROM jobs
                            WHERE active_count <= 0 OR lease_until < ?
                            ORDER BY created ASC
                            """,
                            (now,),
                        ).fetchall()
                        for row in candidates:
                            if used_bytes <= self.max_job_root_bytes:
                                break
                            jid = str(row["id"])
                            try:
                                jdir = self.resolve_job_dir(jid)
                                jsize = self._dir_size(jdir)
                            except ValueError:
                                jsize = 0
                            conn.execute("DELETE FROM jobs WHERE id = ?", (jid,))
                            extra_removed.append(jid)
                            used_bytes = max(0, used_bytes - jsize)
                        conn.execute("COMMIT")
                    except Exception:
                        try:
                            conn.execute("ROLLBACK")
                        except sqlite3.Error:
                            pass
                        raise
                    finally:
                        conn.close()

                for jid in extra_removed:
                    try:
                        shutil.rmtree(self.resolve_job_dir(jid), ignore_errors=True)
                    except ValueError:
                        pass
                removed_ids.extend(extra_removed)

        return len(removed_ids)
