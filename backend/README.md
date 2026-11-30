# Viral Factory API prototype

The API validates video briefs and stores job state in SQLite. Worker endpoints implement atomic job claiming, expiring leases, heartbeat, completion, and failure reporting.

**Important:** this is still orchestration only. No LongCat inference adapter, GPU runtime, moderation pipeline, artifact storage, or deployed public service is connected. `GET /health` deliberately reports `generation_ready: false`.

## Run locally

Requires Python 3.10+.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs.

## Configuration

- `VIRAL_FACTORY_DB_PATH`: SQLite file path (default: `viral_factory.sqlite3` in the working directory).
- `VIRAL_FACTORY_API_KEY`: optional key for public `/v1/*` routes; if set, send `X-API-Key`.
- `VIRAL_FACTORY_WORKER_KEY`: required secret for all `/internal/worker/*` routes. Worker endpoints return HTTP 503 until configured. Send it as `X-Worker-Key`.

Generate high-entropy secrets and keep them outside source control. Use HTTPS in any network deployment.

## Worker protocol

1. `POST /internal/worker/claim` with `{"worker_id":"gpu-worker-01"}`.
2. If a job is returned, retain its `lease_token` privately.
3. Send periodic `POST /internal/worker/{id}/heartbeat` with `worker_id` and `lease_token`.
4. Report success to `/complete` with an HTTPS artifact URL, or failure to `/fail`.
5. Claims are atomic in SQLite. A worker that disappears loses its lease; after expiry, the job is returned to the queue.

The worker API accepts job IDs and lease tokens, never shell commands or arbitrary executable paths. The current API is a single-node prototype; SQLite is not a distributed production queue.

## API

- `GET /health`
- `POST /v1/jobs`
- `GET /v1/jobs/{id}`
- `POST /v1/jobs/{id}/cancel`
- `GET /v1/queue`
- Internal worker endpoints listed above.

## Tests

```bash
pytest -q
```

## Before public deployment

Add user authentication and ownership checks, rate limits and quotas, prompt/content moderation, durable object storage, worker registration/revocation, per-worker isolation, observability, database migrations, and a production database/queue. Never expose the worker key to browsers or mobile clients.
