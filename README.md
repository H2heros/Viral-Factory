# Viral Factory

Viral Factory is an open-source-oriented project for creating short-form videos through a guided creative workflow.

## Project status

**Stage: foundation / architecture.** This repository currently contains the project plan and integration boundaries. It does not yet contain a working video-generation engine, model weights, a deployed service, or a tested mobile application.

## Direction

- Keep the creative assistant, workflow orchestration, generation engine, and export pipeline as separate components.
- Evaluate existing upstream engines before integrating them. The initial candidate is [LongCat-Video](https://github.com/meituan-longcat/LongCat-Video).
- Do not copy upstream source blindly. Preserve upstream attribution, inspect the exact code and model-weight licenses, and pin a reviewed version before integration.
- Never promise unlimited free generation until compute capacity, operating costs, abuse controls, and queue behaviour have been measured.
- Prefer a local or volunteer-worker prototype for early experiments; workers must be opt-in, transparent, and revocable.

## Planned components

1. **Creative planner** — turns a user's idea into a structured brief, scenes, prompts, and shot plan.
2. **Workflow API** — validates requests, tracks jobs, and coordinates stages.
3. **Generation adapter** — a replaceable interface to a selected video engine.
4. **Worker runtime** — runs generation on explicitly available hardware.
5. **Assembler/exporter** — combines generated assets and produces a final video.
6. **Client application** — submits ideas, displays progress, and previews results.

See [the architecture notes](docs/architecture.md) and [the engine integration policy](engine/README.md).

## First milestone

Build a small, measurable proof of concept: one short video request, one compatible worker, one generation backend, job status reporting, and a downloadable result. Record hardware, model revision, license checks, latency, failures, and actual cost per successful output.

## License and third-party components

No project-wide license is declared yet. Third-party projects retain their own licenses. Review each repository's code license, model-weight terms, dependencies, and commercial-use restrictions independently before distribution or commercial use.
