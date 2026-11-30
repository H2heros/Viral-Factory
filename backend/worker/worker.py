"""Opt-in local GPU worker. Runs only the fixed LongCat adapter command."""
from __future__ import annotations

import json
import os
import signal
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx

API = os.getenv("VIRAL_FACTORY_API_URL", "http://127.0.0.1:8000").rstrip("/")
KEY = os.getenv("VIRAL_FACTORY_WORKER_KEY")
WORKER_ID = os.getenv("VIRAL_FACTORY_WORKER_ID", "local-gpu-worker")
ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(os.getenv("LONGCAT_SOURCE_DIR", ROOT / "engine" / "LongCat-Video")).resolve()
CHECKPOINTS = Path(os.getenv("LONGCAT_CHECKPOINT_DIR", ROOT / "weights" / "LongCat-Video")).resolve()
OUTPUTS = Path(os.getenv("VIRAL_FACTORY_OUTPUT_DIR", ROOT / "outputs")).resolve()
HEARTBEAT_SECONDS = 30
GPU_COUNT = max(1, int(os.getenv("LONGCAT_GPU_COUNT", "1")))


def headers():
    if not KEY:
        raise SystemExit("VIRAL_FACTORY_WORKER_KEY must be configured.")
    return {"X-Worker-Key": KEY}


def preflight():
    if not (SOURCE / "longcat_video").is_dir():
        raise SystemExit(f"LongCat source missing: {SOURCE}")
    required = ("tokenizer", "text_encoder", "vae", "scheduler", "dit")
    missing = [name for name in required if not (CHECKPOINTS / name).is_dir()]
    if missing:
        raise SystemExit(f"Missing LongCat checkpoint components: {', '.join(missing)}")
    if not KEY:
        raise SystemExit("VIRAL_FACTORY_WORKER_KEY must be configured.")
    import torch
    if not torch.cuda.is_available():
        raise SystemExit("No CUDA GPU detected. This worker cannot run on CPU.")
    visible = torch.cuda.device_count()
    if visible != GPU_COUNT:
        raise SystemExit(f"LONGCAT_GPU_COUNT={GPU_COUNT}, but {visible} CUDA GPUs are visible.")
    for index in range(visible):
        torch.cuda.set_device(index)
        if not torch.cuda.is_bf16_supported():
            raise SystemExit(f"GPU {index} does not support BF16.")
        props = torch.cuda.get_device_properties(index)
        print(
            f"GPU {index}: {props.name} · {props.total_memory / (1024 ** 3):.1f} GiB VRAM",
            flush=True,
        )
    torch.cuda.set_device(0)
    try:
        import av  # noqa: F401
        sys.path.insert(0, str(SOURCE))
        from longcat_video.pipeline_longcat_video import LongCatVideoPipeline  # noqa: F401
    except Exception as exc:
        raise SystemExit(f"LongCat Python environment is incomplete: {exc}") from exc
    print(
        f"Preflight OK · PyTorch {torch.__version__} · CUDA {torch.version.cuda} · "
        f"GPUs {visible} · ffmpeg {'available' if shutil.which('ffmpeg') else 'not on PATH'}",
        flush=True,
    )


def finalize_audio(video_path: Path, job: dict):
    """Optionally add local Piper narration and/or an operator-supplied music bed."""
    narration = (job.get("voiceover_text") or "").strip()
    music_value = os.getenv("VIRAL_FACTORY_MUSIC_FILE", "").strip()
    if not narration and not music_value:
        return
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("Audio was requested but ffmpeg is not installed.")
    music = Path(music_value).expanduser().resolve() if music_value else None
    if music and not music.is_file():
        raise RuntimeError(f"Configured music file does not exist: {music}")
    with tempfile.TemporaryDirectory(prefix="vf-audio-") as temp_dir:
        voice = None
        if narration:
            model = os.getenv("PIPER_MODEL", "").strip()
            if not model or not Path(model).expanduser().is_file():
                raise RuntimeError(
                    "Voiceover text was supplied but PIPER_MODEL does not point to a local Piper .onnx voice model."
                )
            voice = Path(temp_dir) / "voice.wav"
            piper_command = [
                sys.executable, "-m", "piper", "-m", str(Path(model).expanduser()),
                "-f", str(voice), "--", narration,
            ]
            subprocess.run(piper_command, check=True, capture_output=True, text=True, timeout=300)
        inputs = ["-i", str(video_path)]
        if voice:
            inputs += ["-i", str(voice)]
        if music:
            inputs += ["-stream_loop", "-1", "-i", str(music)]
        filters = []
        if narration and music:
            filters = [
                "[1:a]volume=1.0[voice]",
                "[2:a]volume=0.14[music]",
                "[voice][music]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            ]
            maps = ["-map", "0:v:0", "-map", "[aout]"]
        elif narration or music:
            maps = ["-map", "0:v:0", "-map", "1:a:0"]
        mixed = Path(temp_dir) / "mixed.mp4"
        command = [ffmpeg, "-y", *inputs]
        if filters:
            command += ["-filter_complex", ";".join(filters)]
        command += [*maps, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(mixed)]
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=600)
        if not mixed.is_file() or mixed.stat().st_size < 16:
            raise RuntimeError("ffmpeg did not produce a valid audio/video MP4.")
        os.replace(mixed, video_path)


def heartbeat_loop(job_id: str, lease_token: str, stop: threading.Event,
                   lost: threading.Event):
    while not stop.wait(HEARTBEAT_SECONDS):
        try:
            response = httpx.post(
                f"{API}/internal/worker/{job_id}/heartbeat",
                headers=headers(),
                json={"worker_id": WORKER_ID, "lease_token": lease_token},
                timeout=15,
            )
            response.raise_for_status()
        except Exception as exc:
            print(f"Heartbeat lost for {job_id}: {exc}", file=sys.stderr, flush=True)
            lost.set()
            return


def process_job(job: dict):
    job_id = job["id"]
    token = job["lease_token"]
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    out = OUTPUTS / f"{job_id}.mp4"
    request_data = {
        "prompt": job["prompt"],
        "negative_prompt": job.get("negative_prompt", ""),
        "voiceover_text": job.get("voiceover_text", ""),
        "duration_seconds": job["duration_seconds"],
        "resolution": job["resolution"],
        "aspect_ratio": job["aspect_ratio"],
        "seed": int(job_id.replace("-", "")[:8], 16),
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8",
                                     delete=False) as request_file:
        json.dump(request_data, request_file)
        request_path = Path(request_file.name)
    stop, lost = threading.Event(), threading.Event()
    heartbeat = threading.Thread(
        target=heartbeat_loop, args=(job_id, token, stop, lost), daemon=True
    )
    heartbeat.start()
    command = [
        sys.executable, "-m", "torch.distributed.run",
        "--standalone", "--nnodes=1", f"--nproc_per_node={GPU_COUNT}",
        str(ROOT / "backend" / "worker" / "longcat_inference.py"),
        "--context-parallel-size", str(GPU_COUNT),
        "--source-dir", str(SOURCE),
        "--checkpoint-dir", str(CHECKPOINTS),
        "--request-json", str(request_path),
        "--output-file", str(out),
    ]
    proc = None

    def stop_process():
        if proc is None or proc.poll() is not None:
            return
        try:
            if os.name == "posix":
                os.killpg(proc.pid, signal.SIGTERM)
            else:
                proc.terminate()
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.wait(timeout=10)

    try:
        proc = subprocess.Popen(command, cwd=ROOT, start_new_session=(os.name == "posix"))
        while proc.poll() is None:
            if lost.wait(2):
                stop_process()
                raise RuntimeError("Worker lease lost; generation was stopped.")
        if proc.returncode != 0:
            raise RuntimeError(f"LongCat process exited with code {proc.returncode}.")
        if not out.is_file() or out.stat().st_size < 16:
            raise RuntimeError("LongCat output MP4 is missing or empty.")
        with out.open("rb") as media:
            if media.read(16)[4:8] != b"ftyp":
                raise RuntimeError("LongCat output is not an MP4 container.")
        finalize_audio(out, job)
        with out.open("rb") as media:
            response = httpx.post(
                f"{API}/internal/worker/{job_id}/artifact",
                headers=headers(),
                data={"worker_id": WORKER_ID, "lease_token": token},
                files={"video": (out.name, media, "video/mp4")},
                timeout=600,
            )
        response.raise_for_status()
        print(f"Job {job_id} completed: {response.json().get('artifact_url')}", flush=True)
    except KeyboardInterrupt:
        stop_process()
        raise
    except Exception as exc:
        try:
            httpx.post(
                f"{API}/internal/worker/{job_id}/fail",
                headers=headers(),
                json={"worker_id": WORKER_ID, "lease_token": token, "error": str(exc)[:900]},
                timeout=15,
            )
        except Exception:
            pass
        print(f"Job {job_id} failed: {exc}", file=sys.stderr, flush=True)
    finally:
        stop.set()
        heartbeat.join(timeout=3)
        request_path.unlink(missing_ok=True)


def main():
    print(f"Viral Factory worker {WORKER_ID} -> {API}", flush=True)
    print(f"LongCat source: {SOURCE}", flush=True)
    print(f"LongCat checkpoints: {CHECKPOINTS}", flush=True)
    print(f"Visible GPUs requested: {GPU_COUNT}", flush=True)
    preflight()
    while True:
        try:
            response = httpx.post(
                f"{API}/internal/worker/claim",
                headers=headers(),
                json={"worker_id": WORKER_ID},
                timeout=20,
            )
            response.raise_for_status()
            job = response.json().get("job")
            if job:
                process_job(job)
            else:
                time.sleep(5)
        except KeyboardInterrupt:
            print("Worker stopped by operator.", flush=True)
            return
        except Exception as exc:
            print(f"Worker polling error: {exc}", file=sys.stderr, flush=True)
            time.sleep(10)


if __name__ == "__main__":
    main()
