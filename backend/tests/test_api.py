from fastapi.testclient import TestClient

from app.main import app
from app.schemas import JobCreate
from app.store import JobStore, LeaseInvalid

client = TestClient(app)


def test_health_reports_generation_not_ready():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["generation_ready"] is False


def test_create_and_read_job():
    created = client.post("/v1/jobs", json={
        "prompt": "A tiny red fox runs through a snowy forest at sunrise",
        "duration_seconds": 9, "aspect_ratio": "9:16", "resolution": "480p",
    })
    assert created.status_code == 202
    job = created.json()
    assert job["status"] == "queued"
    fetched = client.get(f"/v1/jobs/{job['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == job["id"]


def test_rejects_invalid_duration_and_extra_fields():
    assert client.post("/v1/jobs", json={
        "prompt": "A valid prompt for a test", "duration_seconds": 12
    }).status_code == 422
    assert client.post("/v1/jobs", json={
        "prompt": "A valid prompt for a test", "unexpected": True
    }).status_code == 422


def test_cancel_queued_job():
    created = client.post("/v1/jobs", json={
        "prompt": "A cinematic paper airplane crosses a sunny room"
    })
    cancelled = client.post(f"/v1/jobs/{created.json()['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_unknown_job_returns_404():
    assert client.get("/v1/jobs/not-a-real-id").status_code == 404


def test_sqlite_store_claim_heartbeat_and_complete(tmp_path):
    store = JobStore(str(tmp_path / "jobs.sqlite3"))
    job = store.create(JobCreate(prompt="A dragon flying above a city at dawn"))
    claim = store.claim("gpu-worker-01")
    assert claim["id"] == job["id"]
    assert claim["status"].value == "running"
    store.heartbeat(job["id"], "gpu-worker-01", claim["lease_token"])
    done = store.finish(
        job["id"], "gpu-worker-01", claim["lease_token"],
        "https://cdn.example.test/video.mp4",
    )
    assert done["status"].value == "succeeded"
    assert done["artifact_url"] == "https://cdn.example.test/video.mp4"


def test_worker_lease_is_required(tmp_path):
    store = JobStore(str(tmp_path / "jobs.sqlite3"))
    job = store.create(JobCreate(prompt="A robot surfing a giant ocean wave"))
    claim = store.claim("worker-abc")
    try:
        store.fail(job["id"], "worker-abc", "wrong-token", "failed")
        assert False, "invalid lease should be rejected"
    except LeaseInvalid:
        pass
    assert store.get(job["id"])["status"].value == "running"
    assert claim["lease_token"]


def test_worker_api_requires_configuration(monkeypatch):
    monkeypatch.delenv("VIRAL_FACTORY_WORKER_KEY", raising=False)
    response = client.post(
        "/internal/worker/claim", json={"worker_id": "worker-test"}
    )
    assert response.status_code == 503


def test_worker_api_claim_and_complete(monkeypatch, tmp_path):
    import app.main as main_module
    monkeypatch.setattr(
        main_module, "job_store", JobStore(str(tmp_path / "worker-api.sqlite3"))
    )
    monkeypatch.setenv("VIRAL_FACTORY_WORKER_KEY", "test-worker-secret")
    created = client.post("/v1/jobs", json={
        "prompt": "A paper lantern floats over a quiet lake at night"
    })
    job_id = created.json()["id"]
    headers = {"X-Worker-Key": "test-worker-secret"}
    claimed = client.post(
        "/internal/worker/claim",
        json={"worker_id": "worker-test"},
        headers=headers,
    )
    assert claimed.status_code == 200
    lease = claimed.json()["job"]
    assert lease["id"] == job_id
    completed = client.post(
        f"/internal/worker/{job_id}/complete",
        json={
            "worker_id": "worker-test",
            "lease_token": lease["lease_token"],
            "artifact_url": "https://cdn.example.test/result.mp4",
        },
        headers=headers,
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "succeeded"


def test_worker_api_rejects_wrong_secret(monkeypatch):
    monkeypatch.setenv("VIRAL_FACTORY_WORKER_KEY", "right-secret")
    response = client.post(
        "/internal/worker/claim",
        json={"worker_id": "worker-test"},
        headers={"X-Worker-Key": "wrong-secret"},
    )
    assert response.status_code == 401
