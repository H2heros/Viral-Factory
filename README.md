# Viral Factory

Viral Factory is an open-source-oriented project for creating short-form videos through a guided creative workflow.

## Project status

**Stage: tested orchestration backend + first LongCat inference adapter.** The official [Meituan LongCat-Video](https://github.com/meituan-longcat/LongCat-Video) repository is linked under `engine/LongCat-Video` as a Git submodule, pinned to upstream commit `58eb336edc5c8c63389838727e40b8c18434e54e`.

The backend validates and stores video jobs in SQLite and exposes authenticated worker claim/lease/heartbeat/completion/failure endpoints. GitHub Actions passes the backend test suite. A one-shot LongCat adapter now invokes the official pipeline with a caller-provided prompt rather than the sample prompt hard-coded in upstream's demo. It has **not yet been run on a compatible GPU**. Model weights are not installed, and there is no deployed service or mobile app.

## Get the source

```bash
git clone --recurse-submodules https://github.com/H2heros/Viral-Factory.git
cd Viral-Factory
```

If you already cloned without submodules:

```bash
git submodule update --init --recursive
```

## Backend and GPU adapter

- API and worker lease protocol: [backend/README.md](backend/README.md)
- One-shot LongCat inference: [backend/worker/README.md](backend/worker/README.md)
- Architecture and distributed-compute safeguards: [docs/architecture.md](docs/architecture.md)

The API uses SQLite for a single-node prototype. Set `VIRAL_FACTORY_WORKER_KEY` before enabling worker routes; set `VIRAL_FACTORY_API_KEY` to protect client API routes. Never expose the worker key in a browser or mobile app.

## Direction

- Keep the creative assistant, workflow orchestration, generation engine, and export pipeline as separate components.
- Use the official upstream engine as a dependency; do not rewrite or silently modify its source.
- Keep upstream attribution and review code, model-weight, and dependency licenses separately.
- Never promise unlimited free generation until compute capacity, operating costs, abuse controls, and queue behaviour have been measured.
- Prefer a local or volunteer-worker prototype for early experiments; workers must be opt-in, transparent, and revocable.

## Planned components

1. **Creative planner** — turns the user's idea into a structured brief, scenes, prompts, and shot plan.
2. **Workflow API** — validates requests, tracks jobs, and coordinates stages.
3. **Generation adapter** — a replaceable interface to LongCat-Video or another reviewed engine.
4. **Worker runtime** — runs generation on explicitly available hardware.
5. **Assembler/exporter** — validates generated media and produces a final video.
6. **Client application** — submits ideas, displays progress, and previews results.

## First generation milestone

Run one real text-to-video inference on a compatible GPU, validate the MP4, record model revision, GPU/VRAM, runtime, failure rate, and energy/cost. The official upstream quick start uses a PyTorch distributed launch and separately downloaded checkpoints. See the [official LongCat repository](https://github.com/meituan-longcat/LongCat-Video).

## Third-party components and licenses

LongCat-Video's upstream repository includes an MIT license (copyright Meituan, 2025). Its model card also states that the model weights are released under MIT. Preserve the upstream license and copyright notice when redistributing covered code or weights. Review current upstream notices and all third-party dependency licenses before shipping.

The Viral Factory project itself does not yet declare a project-wide license. Third-party projects retain their own licenses.
