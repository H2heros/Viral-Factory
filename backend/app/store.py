import os
import sqlite3
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4

from .schemas import JobCreate, JobStatus


class JobNotFound(Exception):
    pass


class InvalidTransition(Exception):
    pass


class LeaseInvalid(Exception):
    pass


def _utc(value: str | None):
    return datetime.fromisoformat(value) if value else None


class JobStore:
    """SQLite job store with atomic worker claims and expiring leases."""

    def __init__(self, database_path: str | None = None) -> None:
        self.database_path = database_path or os.getenv(
            "VIRAL_FACTORY_DB_PATH", "viral_factory.sqlite3"
        )
        self._lock = threading.RLock()
        self._db = sqlite3.connect(
            self.database_path, check_same_thread=False, timeout=30
        )
        self._db.row_factory = sqlite3.Row
        if self.database_path != ":memory:":
            self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA foreign_keys=ON")
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, status TEXT NOT NULL, prompt TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL, aspect_ratio TEXT NOT NULL,
                resolution TEXT NOT NULL, created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL, error TEXT, worker_id TEXT,
                lease_token TEXT, lease_expires_at REAL, artifact_url TEXT,
                artifact_path TEXT, attempt_count INTEGER NOT NULL DEFAULT 0,
                negative_prompt TEXT NOT NULL DEFAULT '',
                voiceover_text TEXT NOT NULL DEFAULT ''
            )
        """)
        columns = {row["name"] for row in self._db.execute("PRAGMA table_info(jobs)")}
        if "artifact_path" not in columns:
            self._db.execute("ALTER TABLE jobs ADD COLUMN artifact_path TEXT")
        if "attempt_count" not in columns:
            self._db.execute(
                "ALTER TABLE jobs ADD COLUMN attempt_count INTEGER NOT NULL DEFAULT 0"
            )
        if "negative_prompt" not in columns:
            self._db.execute(
                "ALTER TABLE jobs ADD COLUMN negative_prompt TEXT NOT NULL DEFAULT ''"
            )
        if "voiceover_text" not in columns:
            self._db.execute(
                "ALTER TABLE jobs ADD COLUMN voiceover_text TEXT NOT NULL DEFAULT ''"
            )
        self._db.execute(
            "CREATE INDEX IF NOT EXISTS idx_jobs_status_created ON jobs(status, created_at)"
        )
        self._db.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _record(row: sqlite3.Row) -> dict:
        item = dict(row)
        item["created_at"] = _utc(item["created_at"])
        item["updated_at"] = _utc(item["updated_at"])
        item["status"] = JobStatus(item["status"])
        return item

    def create(self, request: JobCreate) -> dict:
        now, job_id = self._now(), str(uuid4())
        with self._lock:
            self._db.execute(
                """INSERT INTO jobs
                (id,status,prompt,negative_prompt,voiceover_text,duration_seconds,aspect_ratio,resolution,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (job_id, JobStatus.QUEUED.value, request.prompt, request.negative_prompt,
                 request.voiceover_text, request.duration_seconds, request.aspect_ratio,
                 request.resolution, now, now),
            )
            self._db.commit()
            return self.get(job_id)

    def get(self, job_id: str) -> dict:
        with self._lock:
            row = self._db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if row is None:
                raise JobNotFound(job_id)
            return self._record(row)

    def recent(self, limit: int = 20) -> list[dict]:
        """Return the newest jobs for the single-user local studio."""
        bounded_limit = max(1, min(int(limit), 50))
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",
                (bounded_limit,),
            ).fetchall()
            return [self._record(row) for row in rows]

    def cancel(self, job_id: str) -> dict:
        with self._lock:
            cur = self._db.execute(
                "UPDATE jobs SET status=?, updated_at=? WHERE id=? AND status=?",
                (JobStatus.CANCELLED.value, self._now(), job_id, JobStatus.QUEUED.value),
            )
            self._db.commit()
            if cur.rowcount == 0:
                self.get(job_id)
                raise InvalidTransition("Only queued jobs can be cancelled")
            return self.get(job_id)

    def queue_size(self) -> int:
        with self._lock:
            row = self._db.execute(
                "SELECT COUNT(*) AS n FROM jobs WHERE status=?",
                (JobStatus.QUEUED.value,),
            ).fetchone()
            return int(row["n"])

    def claim(self, worker_id: str, lease_seconds: int = 120) -> dict | None:
        now, token = time.time(), uuid4().hex
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                expired = (JobStatus.RUNNING.value, now)
                self._db.execute(
                    """UPDATE jobs SET status=?, error=?, worker_id=NULL, lease_token=NULL,
                    lease_expires_at=NULL, updated_at=?
                    WHERE status=? AND lease_expires_at IS NOT NULL
                    AND lease_expires_at < ? AND attempt_count >= 3""",
                    (JobStatus.FAILED.value, "Worker lease expired three times.",
                     self._now(), *expired),
                )
                self._db.execute(
                    """UPDATE jobs SET status=?, worker_id=NULL, lease_token=NULL,
                    lease_expires_at=NULL, updated_at=?
                    WHERE status=? AND lease_expires_at IS NOT NULL
                    AND lease_expires_at < ? AND attempt_count < 3""",
                    (JobStatus.QUEUED.value, self._now(), *expired),
                )
                row = self._db.execute(
                    "SELECT id FROM jobs WHERE status=? ORDER BY created_at LIMIT 1",
                    (JobStatus.QUEUED.value,),
                ).fetchone()
                if row is None:
                    self._db.commit()
                    return None
                job_id = row["id"]
                cur = self._db.execute(
                    """UPDATE jobs SET status=?, worker_id=?, lease_token=?,
                    lease_expires_at=?, updated_at=?, attempt_count=attempt_count+1
                    WHERE id=? AND status=?""",
                    (JobStatus.RUNNING.value, worker_id, token, now + lease_seconds,
                     self._now(), job_id, JobStatus.QUEUED.value),
                )
                if cur.rowcount != 1:
                    raise InvalidTransition("Job was claimed concurrently")
                self._db.commit()
                job = self.get(job_id)
                job["lease_token"] = token
                job["lease_expires_at"] = now + lease_seconds
                return job
            except Exception:
                self._db.rollback()
                raise

    def _check_lease(self, job_id: str, worker_id: str, lease_token: str):
        with self._lock:
            row = self._db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if row is None:
                raise JobNotFound(job_id)
            if (row["status"] != JobStatus.RUNNING.value
                    or row["worker_id"] != worker_id
                    or row["lease_token"] != lease_token
                    or row["lease_expires_at"] is None
                    or row["lease_expires_at"] < time.time()):
                raise LeaseInvalid("Worker lease is invalid or expired")
            return row

    def heartbeat(self, job_id: str, worker_id: str, lease_token: str,
                  lease_seconds: int = 120) -> dict:
        with self._lock:
            self._check_lease(job_id, worker_id, lease_token)
            expiry = time.time() + lease_seconds
            self._db.execute(
                "UPDATE jobs SET lease_expires_at=?, updated_at=? WHERE id=?",
                (expiry, self._now(), job_id),
            )
            self._db.commit()
            return {"job_id": job_id, "lease_expires_at": expiry}

    def finish(self, job_id: str, worker_id: str, lease_token: str,
               artifact_url: str, artifact_path: str | None = None) -> dict:
        with self._lock:
            self._check_lease(job_id, worker_id, lease_token)
            self._db.execute(
                """UPDATE jobs SET status=?, artifact_url=?, artifact_path=?, updated_at=?,
                worker_id=NULL, lease_token=NULL, lease_expires_at=NULL WHERE id=?""",
                (JobStatus.SUCCEEDED.value, artifact_url, artifact_path, self._now(), job_id),
            )
            self._db.commit()
            return self.get(job_id)

    def fail(self, job_id: str, worker_id: str, lease_token: str,
             error: str) -> dict:
        with self._lock:
            self._check_lease(job_id, worker_id, lease_token)
            self._db.execute(
                """UPDATE jobs SET status=?, error=?, updated_at=?,
                worker_id=NULL, lease_token=NULL, lease_expires_at=NULL WHERE id=?""",
                (JobStatus.FAILED.value, error[:1000], self._now(), job_id),
            )
            self._db.commit()
            return self.get(job_id)


job_store = JobStore()
