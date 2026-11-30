# Viral Factory

A local-first prototype for creating short-form videos with an opt-in GPU worker.

## Current stage
The repository contains:
- A responsive, installable local PWA studio served by FastAPI.
- SQLite-backed job queue and lease-authenticated worker protocol.
- A continuous local GPU worker that runs a fixed LongCat adapter, validates and uploads MP4 results.
- The official Meituan LongCat-Video source linked as a Git submodule.

**Important:** this is still a private test prototype. No public deployment has been performed. LongCat has not yet been executed on a compatible GPU with official model weights, so a successful real video generation is not yet demonstrated. The first inference target is 480p.

## Free hosted engine experiment
We have documented LTX-2.5 as a candidate public hosted engine that may be callable anonymously, without a provider account or API token. This is only an evaluation path: anonymous ZeroGPU quota is very limited, and the integration is not yet implemented or generation-ready. See [the LTX-2.5 evaluation and acceptance tests](docs/ltx25-anonymous-evaluation.md).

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
Open http://127.0.0.1:8000.

## Tests
```bash
cd backend
python -m pytest -q
```

## Project boundaries
The app remains private and local-first. The project does not promise unlimited free generation: volunteer GPU availability, queue delays, bandwidth, storage, electricity, moderation, security, and support have real constraints. No paid fallback or automatic billing is configured.
