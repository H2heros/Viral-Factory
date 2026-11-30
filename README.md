# Viral Factory

A local-first prototype for creating short-form videos with an opt-in GPU worker.

## Current stage

The repository contains:
- A responsive, installable local PWA studio served by FastAPI.
- SQLite-backed job queue and lease-authenticated worker protocol.
- A continuous local GPU worker that runs a fixed LongCat adapter on one or more GPUs on the same host, validates and uploads MP4 results.
- The official Meituan LongCat-Video source linked as a Git submodule, pinned to upstream commit `58eb336edc5c8c63389838727e40b8c18434e54e`.

**Important:** this is still a private test prototype. No public deployment has been performed. The LongCat adapter has not yet been executed on a compatible GPU with the official model weights, so a successful real video generation is not yet demonstrated. 720p is disabled; the first inference target is 480p. Optional local voiceover (Piper) and operator-supplied licensed music can be mixed with ffmpeg. A Capacitor Android debug APK build is configured in GitHub Actions; the phone remains a client and the GPU backend runs on a separate computer.

## Clone

```bash
git clone --recurse-submodules https://github.com/H2heros/Viral-Factory.git
cd Viral-Factory
```

## Run the local studio

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. The API binds to loopback by default in these instructions.

## Local creative assistant

Optional: install Ollama and a local Qwen model to generate a structured video prompt and storyboard without a hosted AI API. See [backend/PLANNER.md](backend/PLANNER.md).

## Android test APK\n\nSee [mobile/README.md](mobile/README.md). GitHub Actions builds a private debug APK artifact; it is not a Play Store release.\n\n## Prepare and start a GPU worker

See [backend/worker/README.md](backend/worker/README.md) and [backend/worker/AUDIO.md](backend/worker/AUDIO.md). The worker needs a compatible NVIDIA GPU, CUDA/PyTorch environment, the LongCat submodule and separately downloaded official checkpoints. Configure the same `VIRAL_FACTORY_WORKER_KEY` for the API and worker. Never expose this key to the browser.

## Tests

```bash
cd backend
python -m pytest -q
```

## Project boundaries

The planner, UI, orchestration API, engine adapter, worker, and artifact delivery remain separate. The project does not promise unlimited free generation: volunteer GPU availability, queue delays, bandwidth, storage, electricity, moderation, and support all have costs.

See [docs/architecture.md](docs/architecture.md) for implemented scope, limitations, and the first GPU validation plan. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for LongCat attribution and license boundaries.
