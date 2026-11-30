from fastapi.testclient import TestClient
from pathlib import Path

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
    assert client.post("/v1/jobs", json={
        "prompt": "A valid prompt for a test", "resolution": "720p"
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


def test_studio_home_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "LOCAL CREATION STUDIO" in response.text
    assert "/assets/studio.js" in response.text
    assert "/assets/ltx.js" in response.text


def test_worker_uploads_mp4_and_client_can_download(monkeypatch, tmp_path):
    import app.main as main_module
    monkeypatch.setattr(
        main_module, "job_store", JobStore(str(tmp_path / "artifact-jobs.sqlite3"))
    )
    monkeypatch.setattr(main_module, "ARTIFACTS", tmp_path / "artifacts")
    monkeypatch.setenv("VIRAL_FACTORY_WORKER_KEY", "upload-worker-secret")
    created = client.post("/v1/jobs", json={
        "prompt": "A cinematic train moves through a mountain valley at sunrise"
    })
    job_id = created.json()["id"]
    headers = {"X-Worker-Key": "upload-worker-secret"}
    claim = client.post(
        "/internal/worker/claim",
        json={"worker_id": "worker-upload"},
        headers=headers,
    ).json()["job"]
    fake_mp4 = bytes([0, 0, 0, 24]) + b"ftypisom" + bytes([0, 0, 2, 0])
    uploaded = client.post(
        f"/internal/worker/{job_id}/artifact",
        headers=headers,
        data={"worker_id": "worker-upload", "lease_token": claim["lease_token"]},
        files={"video": ("sample.mp4", fake_mp4, "video/mp4")},
    )
    assert uploaded.status_code == 200
    assert uploaded.json()["status"] == "succeeded"
    video = client.get(f"/v1/jobs/{job_id}/video")
    assert video.status_code == 200
    assert video.content == fake_mp4


def test_worker_upload_rejects_invalid_mp4(monkeypatch, tmp_path):
    import app.main as main_module
    monkeypatch.setattr(
        main_module, "job_store", JobStore(str(tmp_path / "bad-artifact.sqlite3"))
    )
    monkeypatch.setattr(main_module, "ARTIFACTS", tmp_path / "bad-artifacts")
    monkeypatch.setenv("VIRAL_FACTORY_WORKER_KEY", "upload-worker-secret")
    created = client.post("/v1/jobs", json={
        "prompt": "A paper kite floats over a beach at sunset"
    })
    job_id = created.json()["id"]
    headers = {"X-Worker-Key": "upload-worker-secret"}
    claim = client.post(
        "/internal/worker/claim",
        json={"worker_id": "worker-upload"},
        headers=headers,
    ).json()["job"]
    uploaded = client.post(
        f"/internal/worker/{job_id}/artifact",
        headers=headers,
        data={"worker_id": "worker-upload", "lease_token": claim["lease_token"]},
        files={"video": ("not-video.mp4", b"this is not an mp4", "video/mp4")},
    )
    assert uploaded.status_code == 422


def test_expired_worker_lease_returns_job_to_queue(tmp_path, monkeypatch):
    import app.store as store_module
    store = JobStore(str(tmp_path / "lease-expiry.sqlite3"))
    job = store.create(JobCreate(prompt="A balloon drifts above a city skyline"))
    claim = store.claim("worker-old", lease_seconds=1)
    monkeypatch.setattr(store_module.time, "time", lambda: claim["lease_expires_at"] + 2)
    replacement = store.claim("worker-new", lease_seconds=120)
    assert replacement["id"] == job["id"]
    assert replacement["worker_id"] == "worker-new"
    assert replacement["lease_token"] != claim["lease_token"]


def test_pwa_manifest_and_service_worker_are_served():
    manifest = client.get("/manifest.webmanifest")
    worker = client.get("/sw.js")
    assert manifest.status_code == 200
    assert manifest.json()["display"] == "standalone"
    assert worker.status_code == 200
    assert 'addEventListener("fetch"' in worker.text


def test_worker_lease_expiry_has_three_attempt_limit(tmp_path, monkeypatch):
    import app.store as store_module
    clock = [1000.0]
    monkeypatch.setattr(store_module.time, "time", lambda: clock[0])
    store = JobStore(str(tmp_path / "attempt-limit.sqlite3"))
    job = store.create(JobCreate(prompt="A tiny spacecraft circles a blue planet"))
    first = store.claim("worker-one", lease_seconds=1)
    assert first["attempt_count"] == 1
    clock[0] += 2
    second = store.claim("worker-two", lease_seconds=1)
    assert second["attempt_count"] == 2
    clock[0] += 2
    third = store.claim("worker-three", lease_seconds=1)
    assert third["attempt_count"] == 3
    clock[0] += 2
    assert store.claim("worker-four") is None
    failed = store.get(job["id"])
    assert failed["status"].value == "failed"
    assert failed["error"] == "Worker lease expired three times."


def test_creative_planner_returns_structured_plan(monkeypatch):
    import app.main as main_module
    async def fake_plan(payload):
        return {
            "title": "Le dernier rayon",
            "enhanced_prompt": "A cinematic golden sunset over a calm ocean with a lone sailboat.",
            "negative_prompt": "text, watermark, blur",
            "visual_style": "cinematic naturalism",
            "lighting": "warm golden hour",
            "storyboard": [
                {"timecode": "0-3s", "visual": "Wide ocean horizon", "action": "Boat enters frame", "camera": "slow aerial push"},
                {"timecode": "3-6s", "visual": "Golden light on the sail", "action": "Boat crosses the sun path", "camera": "gentle tracking shot"},
            ],
        }
    monkeypatch.setattr(main_module, "plan_video", fake_plan)
    response = client.post("/v1/creative/plan", json={
        "idea": "Un voilier traverse la mer au coucher du soleil",
        "duration_seconds": 6,
        "aspect_ratio": "9:16",
    })
    assert response.status_code == 200
    assert response.json()["title"] == "Le dernier rayon"
    assert len(response.json()["storyboard"]) == 2


def test_creative_planner_reports_local_model_unavailable(monkeypatch):
    import app.main as main_module
    from app.planner import PlannerUnavailable
    async def fake_plan(payload):
        raise PlannerUnavailable("Local creative AI unavailable.")
    monkeypatch.setattr(main_module, "plan_video", fake_plan)
    response = client.post("/v1/creative/plan", json={
        "idea": "Une fusée traverse un ciel rempli d'étoiles"
    })
    assert response.status_code == 503


def test_job_store_persists_negative_prompt(tmp_path):
    store = JobStore(str(tmp_path / "negative-prompt.sqlite3"))
    job = store.create(JobCreate(
        prompt="A lone astronaut walks across a red desert",
        negative_prompt="text, logos, blurry motion",
    ))
    assert job["negative_prompt"] == "text, logos, blurry motion"


def test_job_store_persists_voiceover_text(tmp_path):
    store = JobStore(str(tmp_path / "voiceover.sqlite3"))
    job = store.create(JobCreate(
        prompt="A lone astronaut walks across a red desert",
        voiceover_text="Au bout du monde, une nouvelle aventure commence.",
    ))
    assert job["voiceover_text"] == "Au bout du monde, une nouvelle aventure commence."


def test_remote_client_requires_api_key(monkeypatch):
    monkeypatch.delenv("VIRAL_FACTORY_API_KEY", raising=False)
    remote_client = TestClient(app, client=("192.168.1.50", 12345))
    response = remote_client.post("/v1/jobs", json={
        "prompt": "A red balloon floats above the city"
    })
    assert response.status_code == 503


def test_capacitor_origin_is_allowed_for_preflight():
    response = client.options(
        "/v1/jobs",
        headers={
            "Origin": "https://localhost",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-api-key",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://localhost"



def test_audio_finalizer_runs_local_piper_and_ffmpeg(monkeypatch, tmp_path):
    import worker.worker as gpu_worker

    video = tmp_path / "source.mp4"
    video.write_bytes(bytes([0, 0, 0, 24]) + b"ftypisom")
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"local-test-model")
    music = tmp_path / "owned-music.wav"
    music.write_bytes(b"local-test-music")
    commands = []

    monkeypatch.setenv("PIPER_MODEL", str(model))
    monkeypatch.setenv("VIRAL_FACTORY_MUSIC_FILE", str(music))
    monkeypatch.setattr(gpu_worker.shutil, "which", lambda name: "/usr/bin/ffmpeg")

    def fake_run(command, **kwargs):
        commands.append(command)
        if "-m" in command and "piper" in command:
            Path(command[command.index("-f") + 1]).write_bytes(b"RIFFvoice")
        else:
            Path(command[-1]).write_bytes(bytes([0, 0, 0, 24]) + b"ftypisom" + bytes(8))
        return None

    monkeypatch.setattr(gpu_worker.subprocess, "run", fake_run)
    gpu_worker.finalize_audio(video, {"voiceover_text": "Bonjour, bienvenue."})

    assert len(commands) == 2
    assert "piper" in commands[0]
    assert "-filter_complex" in commands[1]
    assert video.read_bytes()[4:8] == b"ftyp"


def test_audio_finalizer_leaves_video_untouched_when_audio_not_requested(monkeypatch, tmp_path):
    import worker.worker as gpu_worker

    video = tmp_path / "silent.mp4"
    original = bytes([0, 0, 0, 24]) + b"ftypisom"
    video.write_bytes(original)
    monkeypatch.delenv("PIPER_MODEL", raising=False)
    monkeypatch.delenv("VIRAL_FACTORY_MUSIC_FILE", raising=False)
    gpu_worker.finalize_audio(video, {})
    assert video.read_bytes() == original


def test_list_recent_jobs_is_newest_first_and_bounded(monkeypatch):
    import app.main as main_module
    store = JobStore(":memory:")
    monkeypatch.setattr(main_module, "job_store", store)
    first = client.post("/v1/jobs", json={"prompt": "A small boat crosses a blue ocean"}).json()
    second = client.post("/v1/jobs", json={"prompt": "A red kite flies over a green field"}).json()
    response = client.get("/v1/jobs?limit=1")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == second["id"]
    assert first["id"] != second["id"]


def test_list_recent_jobs_rejects_invalid_limit():
    assert client.get("/v1/jobs?limit=0").status_code == 422
    assert client.get("/v1/jobs?limit=51").status_code == 422
