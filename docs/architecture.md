# Viral Factory architecture

## Implemented

The repository contains a FastAPI orchestration prototype under `backend/`:

- Validated video-job submission (3–9 seconds, 9:16 / 16:9 / 1:1, 480p / 720p).
- Job lookup, queued-job cancellation, and queue-count endpoints.
- SQLite-backed job persistence (single-node prototype).
- Atomic worker claims, expiring leases, heartbeat, completion, and failure reporting.
- Optional API-key protection via `VIRAL_FACTORY_API_KEY`; worker endpoints require `VIRAL_FACTORY_WORKER_KEY`.
- API and worker-protocol tests run by GitHub Actions.
- Explicit engine readiness reporting. The API does not claim generation is available.

The worker protocol is orchestration only. No GPU worker executable, LongCat inference adapter, model checkpoints, artifact storage, or deployed public service is connected. SQLite is not a distributed production queue.

## Request lifecycle

1. The client submits a text idea and optional constraints.
2. The future creative planner turns the idea into a structured video brief (format, duration, scenes, visual prompts, dialogue/audio notes).
3. The workflow API validates the brief and creates a durable SQLite job.
4. An authenticated worker claims a job and receives a short-lived lease token.
5. The worker periodically heartbeats and reports completion or failure.
6. A future generation adapter invokes the selected upstream engine on compatible hardware.
7. A future assembler validates the output, records metadata, and makes the result available to the client.

## Separation of responsibilities

- **Planner:** creative reasoning only; it must not claim a video exists.
- **API/scheduler:** authentication, quotas, job state, queueing, cancellation, and worker assignment.
- **Adapter:** isolates engine-specific inputs and outputs behind a stable internal contract.
- **Worker:** executes a job on hardware whose owner has explicitly opted in.
- **Assembler:** checks media integrity, performs permitted post-processing, and exports.

## Distributed compute principles

A volunteer worker must:
- be installed and started intentionally by its owner;
- show when it is processing a job and what resources it uses;
- accept only authenticated, signed job instructions;
- never expose arbitrary shell access to the scheduler;
- allow immediate pause, disconnect, and uninstall;
- receive only the minimum job data required;
- report hardware and runtime telemetry without collecting unrelated personal data.

Distributed compute is not automatically free or unlimited. Availability is variable, and queue time, bandwidth, storage, electricity, moderation, security, and support remain real constraints.

## Initial proof-of-concept scope

- One backend engine and one pinned model revision.
- One worker machine with a documented GPU and driver stack.
- One short, non-sensitive test prompt.
- Job states: queued, running, succeeded, failed, cancelled.
- Output validation and reproducible run metadata.
- Measurements: time to first frame, total generation time, peak VRAM, failure rate, and estimated energy/cost.

## Not in scope yet

- Public unlimited service.
- Anonymous access to volunteer workers.
- Multi-engine automatic model selection.
- Production-grade moderation and high-availability infrastructure.
- Public client app, downloadable APK, or deployed inference service.
