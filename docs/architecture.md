# Viral Factory architecture

## Implemented

- Responsive installable PWA studio served by FastAPI (prompt, duration, aspect ratio, queue status, preview and MP4 download).
- Optional local Ollama creative director that creates an enhanced prompt, negative prompt, narration text, and shot storyboard without a hosted LLM API.
- Optional local Piper voice synthesis and ffmpeg audio mixing; optional music is supplied by the worker operator.
- Validated job API with SQLite persistence, lookup, queued-job cancellation, and queue status.
- Authenticated worker claim, expiring leases, heartbeat, failure reporting, and bounded MP4 upload.
- Continuous opt-in GPU worker that polls the API, starts only the fixed LongCat inference script, renews its lease, validates the MP4 container, and uploads the result.
- One-shot LongCat text-to-video adapter using the pinned official upstream submodule. Prompt, duration and initial aspect-ratio dimensions are passed to the upstream pipeline.
- GitHub Actions compile and backend test checks.

## Not yet proven

The GPU adapter has not been executed against downloaded official weights on a compatible CUDA/BF16 GPU in this environment. Therefore generation is not marked ready. VRAM fit, aspect-ratio quality, output duration, runtime, and reliability require a real GPU smoke test. 720p is intentionally not offered.

## Local workflow

1. Start the FastAPI server on loopback.
2. Start the GPU worker on a machine where the owner explicitly opted in.
3. Submit a job from the local studio.
4. The worker claims it, generates the MP4, uploads it through its lease-authenticated endpoint, and the studio displays the actual uploaded file.

## Security boundaries

- Worker routes require a separate high-entropy secret.
- The worker executes a fixed Python adapter command; it never accepts arbitrary shell commands from the API.
- Creative-plan output is rendered with text nodes rather than injected HTML.
- MP4 upload is capped at 300 MB, requires an MP4 content type and `ftyp` container signature, and is written under a server-controlled artifact directory.
- A job can only be completed by the worker holding its current unexpired lease.
- The studio is intended for local testing only. Remote LAN access requires an API key; default CORS allows only local Capacitor origins. No public deployment, user accounts, quotas, content moderation, or multi-tenant isolation exists yet.

## Distributed compute principles

Volunteer workers must be intentionally installed, transparent about resource use, authenticated, pauseable, revocable, and restricted to a fixed job protocol. Workers should receive minimum necessary job data. The scheduler must never send arbitrary shell commands.

Distributed compute is not automatically free or unlimited. Availability, queue time, bandwidth, storage, electricity, moderation, security, and support remain real constraints.

## First proof-of-concept measurements

Record the GPU model, VRAM, driver/CUDA/PyTorch versions, peak VRAM, generation time, output resolution/duration, failure rate, and energy/cost for each test.


## Explicit product gaps

- Audio is optional and local: Piper narration and operator-supplied licensed music can be muxed. There is no automatic music composition or audio upload from the app.
- Capacitor Android debug APK build is configured in GitHub Actions; the phone remains a client and the GPU backend stays on a separate computer.
- The creative planner requires a separately installed local Ollama model; it is optional and is not bundled.
- There is no user account system, multi-tenant privacy boundary, quota system, moderation pipeline, production distributed queue, or public deployment.

- The Capacitor APK is a LAN client only; it does not run LongCat or embed GPU weights on Android. The Android workflow must complete successfully before an installable debug APK artifact is available.
