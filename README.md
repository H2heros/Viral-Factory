# Viral Factory

Viral Factory is an open-source-oriented project for creating short-form videos through a guided creative workflow.

## Project status

**Stage: backend API prototype + upstream engine linked.** The official [Meituan LongCat-Video](https://github.com/meituan-longcat/LongCat-Video) repository is linked under `engine/LongCat-Video` as a Git submodule, pinned to upstream commit `58eb336edc5c8c63389838727e40b8c18434e54e`.

The submodule link is in place. A first FastAPI backend now validates and queues video jobs, exposes job status/cancellation, and has automated API tests. It deliberately does not claim generation is available. The engine has **not** yet been installed or executed in this project. Model weights are not included; they must be downloaded separately from the official model host. There is not yet a deployed generation service or tested mobile application.

## Get the source

Clone this repository and initialize the engine submodule:

```bash
git clone --recurse-submodules https://github.com/H2heros/Viral-Factory.git
cd Viral-Factory
```

If you already cloned without submodules:

```bash
git submodule update --init --recursive
```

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

See [the backend API prototype](backend/README.md), [the architecture notes](docs/architecture.md), and [the engine integration policy](engine/README.md).

## First milestone

Build a small, measurable proof of concept: one short video request, one compatible worker, one generation backend, job status reporting, and a downloadable result. Record hardware, model revision, license checks, latency, failures, and actual cost per successful output.

## Third-party components and licenses

LongCat-Video's upstream repository includes an MIT license (copyright Meituan, 2025). Its model card also states that the model weights are released under MIT. Preserve the upstream license and copyright notice when redistributing covered code or weights. Review the current upstream notices and all third-party dependency licenses before shipping.

The Viral Factory project itself does not yet declare a project-wide license. Third-party projects retain their own licenses.
