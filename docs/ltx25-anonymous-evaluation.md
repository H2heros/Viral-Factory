# LTX-2.5 anonymous hosted-engine evaluation

Status: research candidate only; not wired into the job API and not validated end-to-end from Viral Factory.

## Why evaluate it

The official Lightricks Space is publicly reachable and currently reports "Running on Zero":
- https://huggingface.co/spaces/Lightricks/LTX-2.5
- The Space iframe host is https://lightricks-ltx-2-5.hf.space
- Hugging Face documents public Gradio Spaces as callable APIs and documents anonymous ZeroGPU usage.

This could avoid provisioning our own GPU and avoid putting a Hugging Face token in the private Viral Factory backend. It is an experiment, not a promise of unlimited free generation.

## Hard limits

- Hugging Face documents 2 minutes/day for unauthenticated ZeroGPU usage; free authenticated accounts get 5 minutes/day.
- Quota resets 24 hours after first GPU use. Queue availability and runtime are not guaranteed.
- The model card/weights may have gated access or separate license terms for self-hosting. The public demo being callable does not grant permission to download/rehost weights.
- Public Space calls send prompts and any uploaded conditioning images to a third-party hosted service. Do not send private or sensitive material.
- Public Space availability, endpoint names, input schema, output schema, and generated-file retention must be checked live before implementation.
- Anonymous use does not make the generation private: the provider operates the public service. The Viral Factory app itself can remain un-deployed and private.

## Integration design if the live API test passes

Keep the existing FastAPI job queue and studio UI. Add a provider interface rather than replacing LongCat:
- `longcat-local-worker`: existing opt-in GPU worker.
- `huggingface-ltx25-public-space`: optional remote Gradio client using anonymous requests only.

The remote provider must:
1. Discover the Space's published Gradio API schema at runtime or use a schema pinned from a verified live inspection.
2. Submit only supported fields (prompt, duration, aspect ratio/size, seed if available).
3. Poll the queue and retrieve the completed MP4.
4. Validate that the returned artifact is an actual MP4 before marking the job succeeded.
5. Apply strict timeouts, file-size limits, and error mapping for quota exhausted, queue unavailable, endpoint changed, and provider failure.
6. Never ask for a token, create an account, request billing details, or silently fall back to paid compute.
7. Make clear in the UI that this mode uses a public third-party Space and is subject to anonymous shared quota.

Do not expose a Gradio API endpoint directly to the Android client as a permanent integration until CORS, file retrieval, queue behavior, abuse controls, and provider terms have been checked. Prefer server-side proxying through the existing API, with no user secret.

## Acceptance test before enabling this provider

- Anonymous request succeeds without cookies or Authorization header.
- One short clip can be generated within the documented anonymous quota.
- Response yields a downloadable MP4, not a preview-only image or a temporary path inaccessible to the backend.
- MP4 decodes with ffprobe and contains the expected video stream; audio presence is recorded separately.
- Measure queue wait, generation time, resolution, duration, file size, and whether the same anonymous quota is consumed as expected.
- Repeat once to confirm quota/error behavior. Do not represent a single success as unlimited availability.

## Current decision

LTX-2.5 public Space is the first remote candidate to test because it is publicly running on ZeroGPU and Hugging Face documents anonymous API calls. LongCat remains the existing local-worker path. No code path is marked generation-ready until a real MP4 has been generated and validated.
