# Viral Factory API prototype

This is the first executable backend slice. It accepts a video brief, validates it, creates a job record, and exposes job status/cancellation endpoints.

**Important:** this is not a video generator. Jobs remain queued because no GPU worker or LongCat inference adapter is connected. The health endpoint deliberately reports `generation_ready: false`.

## Run locally

Requires Python 3.10+.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open the interactive API docs at http://127.0.0.1:8000/docs.

## API

- `GET /health` — service status and explicit generation readiness.
- `POST /v1/jobs` — enqueue a validated request (HTTP 202).
- `GET /v1/jobs/{id}` — read a job.
- `POST /v1/jobs/{id}/cancel` — cancel a queued job.
- `GET /v1/queue` — queued job count.

Example request:

```json
{
  "prompt": "A tiny red fox runs through a snowy forest at sunrise",
  "duration_seconds": 9,
  "aspect_ratio": "9:16",
  "resolution": "480p"
}
```

If `VIRAL_FACTORY_API_KEY` is set, all `/v1/*` routes require the matching `X-API-Key` header. Keep the key secret.

## Tests

```bash
pip install -r requirements.txt
pytest -q
```

## Prototype limitations

- Job records and queue are in memory; a restart clears them.
- One API process only; no durable queue, database, user accounts, quotas, or multi-worker scheduling.
- No worker claims jobs and no generation is executed.
- Do not expose this prototype publicly as a production service.
- Add durable storage, authentication/authorization, rate limits, moderation, signed worker leases, artifact storage, and observability before public deployment.
