# Viral Factory architecture

## Implemented

- FastAPI job API with validation, lookup, cancellation, and queue status.
- SQLite-backed job persistence for a single-node prototype.
- Authenticated worker claim, expiring lease, heartbeat, completion, and failure protocol.
- GitHub Actions backend tests; the latest completed run for the backend protocol passed.
- One-shot LongCat text-to-video adapter at `backend/worker/longcat_inference.py`. It loads the official upstream pipeline dynamically, accepts a caller prompt, and writes an MP4 when run on a compatible CUDA GPU with downloaded checkpoints.

The inference adapter is code-complete as an initial integration, but it has not been executed on a GPU in this project. It is not yet connected to the queue worker loop or artifact upload. SQLite is not a distributed production queue.

## Request lifecycle

1. The client submits an idea and constraints.
2. The future creative planner creates a structured brief (format, duration, scenes, visual prompts, dialogue/audio notes).
3. The workflow API validates and persists a job.
4. An authenticated worker claims the job and receives a short-lived lease.
5. A future continuous worker invokes the LongCat adapter on compatible hardware.
6. The worker heartbeats and reports completion or failure.
7. A future artifact service validates and serves the resulting MP4.

## Separation of responsibilities

- **Planner:** creative reasoning only; never claims a video exists.
- **API/scheduler:** authentication, quotas, job state, queueing, cancellation, worker assignment.
- **Adapter:** isolates engine-specific inputs and outputs.
- **Worker:** executes a job only on hardware whose owner opted in.
- **Assembler/artifact service:** validates media, records metadata, and serves output.

## Distributed compute safeguards

Volunteer workers must be intentionally installed, transparent about resource use, authenticated, pauseable, revocable, and restricted to a fixed job protocol. The scheduler must never send arbitrary shell commands. Workers should receive minimum necessary job data.

Distributed compute is not automatically free or unlimited. Availability, queue time, bandwidth, storage, electricity, moderation, security, and support remain real constraints.

## Initial proof of concept

- One pinned upstream engine revision.
- One documented GPU/driver stack and official checkpoint.
- One short, non-sensitive text-to-video prompt.
- Job lifecycle and output validation.
- Measurements: latency, peak VRAM, failure rate, energy/cost.

## Not implemented yet

- Continuous queue-consuming GPU worker.
- Artifact upload/storage and authenticated download.
- Creative assistant/planner and web/mobile studio.
- Public deployment, moderation, quotas, and production database/queue.
- Measured free or unlimited generation.
