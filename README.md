# Viral Factory

Viral Factory is an open-source-oriented project for creating short-form videos through a guided creative workflow.

## Project status

**Stage: backend orchestration prototype + official upstream engine linked.** The official [Meituan LongCat-Video](https://github.com/meituan-longcat/LongCat-Video) repository is linked under `engine/LongCat-Video` as a Git submodule, pinned to upstream commit `58eb336edc5c8c63389838727e40b8c18434e54e`.

The backend now validates and stores video jobs in SQLite and exposes authenticated worker claim/lease/heartbeat/completion/failure endpoints. GitHub Actions currently passes the backend test suite. This is not yet a video generator: LongCat inference is not connected, model weights are not installed, and there is no deployed service or tested mobile app.

## Get the source

```bash
git clone --recurse-submodules https://github.com/H2heros/Viral-Factory.git
cd Viral-Factory
```

If you already cloned without submodules:

```bash
git submodule update --init --recursive
```

## Backend

See [backend/README.md](backend/README.md) for setup and worker protocol. The API uses SQLite for a single-node prototype. Set `VIRAL_FACTORY_WORKER_KEY` before enabling worker routes; set `VIRAL_FACTORY_API_KEY` to protect client API routes. Never expose the worker key in a browser or mobile app.

## Direction

- Keep the creative assistant, workflow orchestration, generation engine, and export pipeline as separate components.
- Use the official upstream engine as a dependency; do not rewrite or silently modify its source.
- Keep upstream attribution and review code, model-weight, and dependency licenses separately.
- Never promise unlimited free generation until compute capacity, operating costs, abuse controls, and queue behaviour have been measured.
- Prefer a local or volunteer-worker prototype for early experiments; workers must be opt-in, transparent, and revocable.

## Planned components

1. **Creative planner** — turns a user's idea into a structured brief, scenes, prompts, and shot plan.
2. **Workflow API** — validates requests, tracks jobs, and coordinates stages.
3. **Generation adapter** — a replaceable interface to LongCat-Video or another reviewed engine.
4. **Worker runtime** — runs generation on explicitly available hardware.
5. **Assembler/exporter** — combines generated assets and produces a final video.
6. **Client application** — submits ideas, displays progress, and previews results.

## First generation milestone

Run one real text-to-video inference on a compatible GPU, validate the MP4, record model revision, GPU/VRAM, runtime, failure rate, and energy/cost. The official upstream quick start uses `torchrun run_demo_text_to_video.py --checkpoint_dir=...`; its published setup requires a compatible CUDA/PyTorch environment and separately downloaded checkpoints. See the [official LongCat repository](https://github.com/meituan-longcat/LongCat-Video).

## Third-party components and licenses

LongCat-Video's upstream repository includes an MIT license (copyright Meituan, 2025). Its model card also states that the model weights are released under MIT. Preserve the upstream license and copyright notice when redistributing covered code or weights. Review current upstream notices and all third-party dependency licenses before shipping.

The Viral Factory project itself does not yet declare a project-wide license. Third-party projects retain their own licenses.
