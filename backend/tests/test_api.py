from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_generation_not_ready():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["generation_ready"] is False


def test_create_and_read_job():
    created = client.post(
        "/v1/jobs",
        json={
            "prompt": "A tiny red fox runs through a snowy forest at sunrise",
            "duration_seconds": 9,
            "aspect_ratio": "9:16",
            "resolution": "480p",
        },
    )
    assert created.status_code == 202
    job = created.json()
    assert job["status"] == "queued"
    assert job["duration_seconds"] == 9

    fetched = client.get(f"/v1/jobs/{job['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == job["id"]


def test_rejects_invalid_duration_and_extra_fields():
    too_long = client.post(
        "/v1/jobs",
        json={"prompt": "A valid prompt for a test", "duration_seconds": 12},
    )
    assert too_long.status_code == 422

    extra = client.post(
        "/v1/jobs",
        json={"prompt": "A valid prompt for a test", "unexpected": True},
    )
    assert extra.status_code == 422


def test_cancel_queued_job():
    created = client.post(
        "/v1/jobs",
        json={"prompt": "A cinematic paper airplane crosses a sunny room"},
    )
    job_id = created.json()["id"]
    cancelled = client.post(f"/v1/jobs/{job_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_unknown_job_returns_404():
    response = client.get("/v1/jobs/not-a-real-id")
    assert response.status_code == 404
