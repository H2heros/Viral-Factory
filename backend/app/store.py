from datetime import datetime, timezone
from queue import Queue
from threading import Lock
from uuid import uuid4

from .schemas import JobCreate, JobStatus


class JobNotFound(Exception):
    pass


class InvalidTransition(Exception):
    pass


class JobStore:
    """Single-process prototype store. Replace with durable storage before deployment."""

    def __init__(self) -> None:
        self._jobs: dict[str, dict] = {}
        self._queue: Queue[str] = Queue()
        self._lock = Lock()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def create(self, request: JobCreate) -> dict:
        now = self._now()
        job_id = str(uuid4())
        record = {
            "id": job_id,
            "status": JobStatus.QUEUED,
            "prompt": request.prompt,
            "duration_seconds": request.duration_seconds,
            "aspect_ratio": request.aspect_ratio,
            "resolution": request.resolution,
            "created_at": now,
            "updated_at": now,
            "error": None,
        }
        with self._lock:
            self._jobs[job_id] = record
            self._queue.put(job_id)
        return record.copy()

    def get(self, job_id: str) -> dict:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                raise JobNotFound(job_id)
            return record.copy()

    def cancel(self, job_id: str) -> dict:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                raise JobNotFound(job_id)
            if record["status"] != JobStatus.QUEUED:
                raise InvalidTransition(
                    f"Only queued jobs can be cancelled in this prototype; current status: {record['status'].value}"
                )
            record["status"] = JobStatus.CANCELLED
            record["updated_at"] = self._now()
            return record.copy()

    def queue_size(self) -> int:
        with self._lock:
            return sum(1 for job in self._jobs.values() if job["status"] == JobStatus.QUEUED)


job_store = JobStore()
