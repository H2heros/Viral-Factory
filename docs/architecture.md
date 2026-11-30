# Initial architecture

## Request lifecycle

1. The client submits a text idea and optional constraints.
2. The creative planner returns a structured video brief (format, duration target, scenes, visual prompts, dialogue/audio notes).
3. The workflow API validates the brief and creates a job.
4. A worker advertises its capabilities (engine, model revision, available memory, supported resolution and duration).
5. The scheduler assigns only jobs compatible with that worker.
6. The generation adapter invokes the selected upstream engine.
7. The assembler validates the output, records metadata, and makes the result available to the client.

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
- Monetisation, payment handling, or guaranteed service levels.
- Production-grade moderation and high-availability infrastructure.
