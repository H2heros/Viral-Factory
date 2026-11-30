import hmac
import os

from fastapi import Depends, FastAPI, Header, HTTPException, status

from .schemas import (
    HealthView, JobCreate, JobView, WorkerClaim, WorkerLease,
    WorkerFinish, WorkerFail,
)
from .store import InvalidTransition, JobNotFound, LeaseInvalid, job_store

app = FastAPI(
    title="Viral Factory API",
    version="0.2.0",
    description="Job orchestration prototype. Video inference is not connected yet.",
)


def check_api_key(x_api_key: str | None = Header(default=None)) -> None:
    configured_key = os.getenv("VIRAL_FACTORY_API_KEY")
    if configured_key and (
        not x_api_key or not hmac.compare_digest(x_api_key, configured_key)
    ):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


def check_worker_key(x_worker_key: str | None = Header(default=None)) -> None:
    configured_key = os.getenv("VIRAL_FACTORY_WORKER_KEY")
    if not configured_key:
        raise HTTPException(status_code=503, detail="Worker API is not configured")
    if not x_worker_key or not hmac.compare_digest(x_worker_key, configured_key):
        raise HTTPException(status_code=401, detail="Invalid or missing worker key")


def lease_error(exc: Exception):
    if isinstance(exc, JobNotFound):
        raise HTTPException(status_code=404, detail="Job not found")
    raise HTTPException(status_code=409, detail=str(exc))


@app.get("/health", response_model=HealthView)
def health() -> HealthView:
    return HealthView(
        status="ok", service="viral-factory-api", generation_ready=False,
        note="SQLite job orchestration is available; no GPU inference adapter is connected.",
    )


@app.post("/v1/jobs", response_model=JobView, status_code=202,
          dependencies=[Depends(check_api_key)])
def create_job(payload: JobCreate) -> JobView:
    return JobView(**job_store.create(payload))


@app.get("/v1/jobs/{job_id}", response_model=JobView,
         dependencies=[Depends(check_api_key)])
def get_job(job_id: str) -> JobView:
    try:
        return JobView(**job_store.get(job_id))
    except JobNotFound:
        raise HTTPException(status_code=404, detail="Job not found")


@app.post("/v1/jobs/{job_id}/cancel", response_model=JobView,
          dependencies=[Depends(check_api_key)])
def cancel_job(job_id: str) -> JobView:
    try:
        return JobView(**job_store.cancel(job_id))
    except JobNotFound:
        raise HTTPException(status_code=404, detail="Job not found")
    except InvalidTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.get("/v1/queue", dependencies=[Depends(check_api_key)])
def queue_status() -> dict[str, int]:
    return {"queued_jobs": job_store.queue_size()}


@app.post("/internal/worker/claim", dependencies=[Depends(check_worker_key)])
def worker_claim(payload: WorkerClaim):
    return {"job": job_store.claim(payload.worker_id)}


@app.post("/internal/worker/{job_id}/heartbeat",
          dependencies=[Depends(check_worker_key)])
def worker_heartbeat(job_id: str, payload: WorkerLease):
    try:
        return job_store.heartbeat(job_id, payload.worker_id, payload.lease_token)
    except (JobNotFound, LeaseInvalid) as exc:
        lease_error(exc)


@app.post("/internal/worker/{job_id}/complete", response_model=JobView,
          dependencies=[Depends(check_worker_key)])
def worker_complete(job_id: str, payload: WorkerFinish):
    try:
        return JobView(**job_store.finish(
            job_id, payload.worker_id, payload.lease_token, str(payload.artifact_url)
        ))
    except (JobNotFound, LeaseInvalid) as exc:
        lease_error(exc)


@app.post("/internal/worker/{job_id}/fail", response_model=JobView,
          dependencies=[Depends(check_worker_key)])
def worker_fail(job_id: str, payload: WorkerFail):
    try:
        return JobView(**job_store.fail(
            job_id, payload.worker_id, payload.lease_token, payload.error
        ))
    except (JobNotFound, LeaseInvalid) as exc:
        lease_error(exc)
