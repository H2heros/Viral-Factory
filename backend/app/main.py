import hmac
import os
import re
import tempfile
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .schemas import (
    HealthView, JobCreate, JobView, WorkerClaim, WorkerLease,
    WorkerFinish, WorkerFail,
)
from .store import InvalidTransition, JobNotFound, LeaseInvalid, job_store
from .planner import PlannerUnavailable, plan_video
from .schemas import CreativePlan, IdeaRequest

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
ARTIFACTS = Path(os.getenv("VIRAL_FACTORY_ARTIFACT_DIR", str(ROOT / "artifacts"))).resolve()
MAX_VIDEO_BYTES = 300 * 1024 * 1024

app = FastAPI(
    title="Viral Factory API",
    version="0.4.0",
    description="Local-first video creation studio and worker orchestration.",
)
cors_origins = [
    origin.strip() for origin in os.getenv(
        "VIRAL_FACTORY_CORS_ORIGINS",
        "capacitor://localhost,http://localhost,https://localhost",
    ).split(",") if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key", "X-Worker-Key"],
)
if FRONTEND.is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")


def check_api_key(
    request: Request,
    x_api_key: str | None = Header(default=None),
) -> None:
    configured_key = os.getenv("VIRAL_FACTORY_API_KEY")
    remote_client = request.client.host if request.client else "unknown"
    is_loopback = remote_client in {"127.0.0.1", "::1", "testclient"}
    if not configured_key and not is_loopback:
        raise HTTPException(
            status_code=503,
            detail="Set VIRAL_FACTORY_API_KEY before allowing access from another device.",
        )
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


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def studio():
    index = FRONTEND / "index.html"
    if not index.is_file():
        raise HTTPException(status_code=503, detail="Studio files are missing")
    return index.read_text(encoding="utf-8")


@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest():
    path = FRONTEND / "manifest.webmanifest"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="PWA manifest is missing")
    return FileResponse(path, media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    path = FRONTEND / "sw.js"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Service worker is missing")
    return FileResponse(path, media_type="application/javascript")


@app.get("/health", response_model=HealthView)
def health() -> HealthView:
    return HealthView(
        status="ok", service="viral-factory-local",
        generation_ready=False,
        note="API and local studio are available. Generation requires a separately started, compatible GPU worker and official checkpoints.",
    )


@app.post("/v1/creative/plan", response_model=CreativePlan,
          dependencies=[Depends(check_api_key)])
async def creative_plan(payload: IdeaRequest) -> CreativePlan:
    try:
        return await plan_video(payload)
    except PlannerUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/v1/jobs", response_model=JobView, status_code=202,
          dependencies=[Depends(check_api_key)])
def create_job(payload: JobCreate) -> JobView:
    return JobView(**job_store.create(payload))


@app.get("/v1/jobs", response_model=list[JobView],
         dependencies=[Depends(check_api_key)])
def list_jobs(limit: int = Query(default=20, ge=1, le=50)) -> list[JobView]:
    return [JobView(**job) for job in job_store.recent(limit)]


@app.get("/v1/jobs/{job_id}", response_model=JobView,
         dependencies=[Depends(check_api_key)])
def get_job(job_id: str) -> JobView:
    try:
        return JobView(**job_store.get(job_id))
    except JobNotFound:
        raise HTTPException(status_code=404, detail="Job not found")


@app.get("/v1/jobs/{job_id}/video", dependencies=[Depends(check_api_key)])
def get_video(job_id: str):
    try:
        job = job_store.get(job_id)
    except JobNotFound:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"].value != "succeeded" or not job.get("artifact_path"):
        raise HTTPException(status_code=404, detail="Video is not available")
    path = Path(job["artifact_path"]).resolve()
    if not path.is_relative_to(ARTIFACTS) or not path.is_file():
        raise HTTPException(status_code=404, detail="Video file is missing")
    return FileResponse(path, media_type="video/mp4", filename=f"viral-factory-{job_id}.mp4")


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


@app.post("/internal/worker/{job_id}/artifact", response_model=JobView,
          dependencies=[Depends(check_worker_key)])
async def worker_upload_artifact(
    job_id: str,
    worker_id: str = Form(...),
    lease_token: str = Form(...),
    video: UploadFile = File(...),
):
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", job_id):
        raise HTTPException(status_code=400, detail="Invalid job identifier")
    if video.content_type not in {"video/mp4", "application/octet-stream"}:
        raise HTTPException(status_code=415, detail="Only MP4 uploads are accepted")
    try:
        job_store._check_lease(job_id, worker_id, lease_token)
    except (JobNotFound, LeaseInvalid) as exc:
        lease_error(exc)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    target = (ARTIFACTS / f"{job_id}.mp4").resolve()
    if not target.is_relative_to(ARTIFACTS):
        raise HTTPException(status_code=400, detail="Invalid artifact path")
    fd, temp_name = tempfile.mkstemp(prefix=f"{job_id}-", suffix=".part", dir=ARTIFACTS)
    size = 0
    prefix = b""
    try:
        with os.fdopen(fd, "wb") as out:
            while chunk := await video.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_VIDEO_BYTES:
                    raise HTTPException(status_code=413, detail="MP4 exceeds 300 MB")
                if len(prefix) < 16:
                    prefix += chunk[:16 - len(prefix)]
                out.write(chunk)
        if size < 16 or prefix[4:8] != b"ftyp":
            raise HTTPException(status_code=422, detail="Uploaded file is not a valid MP4 container")
        os.replace(temp_name, target)
        try:
            result = job_store.finish(
                job_id, worker_id, lease_token,
                f"/v1/jobs/{job_id}/video", str(target),
            )
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return JobView(**result)
    except Exception:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
        raise
    finally:
        await video.close()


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
