import hmac
import os

from fastapi import Depends, FastAPI, Header, HTTPException, status

from .schemas import HealthView, JobCreate, JobView
from .store import InvalidTransition, JobNotFound, job_store

app = FastAPI(
    title="Viral Factory API",
    version="0.1.0",
    description="Prototype job API. It queues requests; it does not generate video yet.",
)


def check_api_key(x_api_key: str | None = Header(default=None)) -> None:
    configured_key = os.getenv("VIRAL_FACTORY_API_KEY")
    if configured_key and (
        not x_api_key or not hmac.compare_digest(x_api_key, configured_key)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )


@app.get("/health", response_model=HealthView)
def health() -> HealthView:
    return HealthView(
        status="ok",
        service="viral-factory-api",
        generation_ready=False,
        note="API prototype is running; no GPU worker or model is connected.",
    )


@app.post(
    "/v1/jobs",
    response_model=JobView,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(check_api_key)],
)
def create_job(payload: JobCreate) -> JobView:
    return JobView(**job_store.create(payload))


@app.get(
    "/v1/jobs/{job_id}",
    response_model=JobView,
    dependencies=[Depends(check_api_key)],
)
def get_job(job_id: str) -> JobView:
    try:
        return JobView(**job_store.get(job_id))
    except JobNotFound:
        raise HTTPException(status_code=404, detail="Job not found")


@app.post(
    "/v1/jobs/{job_id}/cancel",
    response_model=JobView,
    dependencies=[Depends(check_api_key)],
)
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
