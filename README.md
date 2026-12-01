# Viral Factory

A local-first short-video studio with a public LTX-2.5 demo, a LongCat GPU-worker path, and an experimental Android-native video engine track.

## Current stage

- Responsive installable PWA studio and Capacitor Android client.
- **LTX-2.5 public browser adapter:** calls the official Lightricks Hugging Face Space through its public Gradio API. No local GPU, Hugging Face account, API token, or payment setup is required to attempt a generation.
- **LongCat local worker:** official Meituan LongCat-Video source is linked as a Git submodule; the fixed inference adapter targets one or more local NVIDIA GPUs.
- **Android device diagnostics:** a native Capacitor plugin probes the real Vulkan physical device, GPU driver/API, compute queues, memory, storage, and thermal state. This is diagnostic only; it does not yet generate video locally.
- **Wan2.1 mobile engine:** pinned `stable-diffusion.cpp` Android/Vulkan source and a checksum-locked 4.725 GB model pack are prepared for an offline device test. The engine is not yet built into the APK or validated on the Xiaomi 15T Pro.
- SQLite-backed job queue, lease-authenticated worker protocol, recent job history, and queued-job cancellation for the LongCat path.
- Creative prompt planner via optional local Ollama; optional local Piper voiceover and operator-supplied licensed music on the LongCat path.

## Important limits — read before generating

The LTX-2.5 route sends the prompt directly to a third-party public Hugging Face Space operated by Lightricks. Do not send private or confidential content. The public queue can be busy or unavailable. Anonymous ZeroGPU visitors have 2 GPU minutes per day, and the LTX Space requests an xlarge GPU, which consumes quota at 2×. A short request may use most or all of the anonymous daily allowance. A first successful short generation has been confirmed from the Android app, but future availability is not guaranteed.

The LTX Space currently exposes 1–5 second output; Viral Factory limits the anonymous mode to 3 seconds and 512×896 portrait (or corresponding landscape/square dimensions) to stay within the smallest practical quota request. This is a conservative attempt, not a guarantee of availability or output.

LongCat remains the higher-duration local path (3–9 seconds, 480p target), but it requires a compatible NVIDIA BF16 GPU and separately downloaded official checkpoints. It has not yet been executed successfully in this environment.

No paid fallback, automatic billing, public deployment, or unlimited-generation promise is configured.

## Clone

Clone the repository with its LongCat submodule:
git clone --recurse-submodules https://github.com/H2heros/Viral-Factory.git

## Run the local studio

From the repository root, enter the backend directory, install requirements, and start FastAPI:
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000. Select LTX-2.5 to attempt a public hosted generation directly from the browser, or select LongCat and configure the local API/worker connection.

## On-device generation roadmap

See [docs/MEDIATEK_NPU_VIDEO_ROADMAP.md](docs/MEDIATEK_NPU_VIDEO_ROADMAP.md), [docs/on-device-video-generation.md](docs/on-device-video-generation.md), and [engine/wan/README.md](engine/wan/README.md) for the Android-native evaluation and the MediaTek NPU integration plan. The app now contains a real Vulkan hardware probe; the Wan2.1 runtime and weights are pinned but not yet packaged or tested on the Xiaomi 15T Pro. No local unlimited-generation claim is made until real-device tests pass.

## Tests

Run python -m pytest -q from the backend directory. GitHub Actions also syntax-checks both browser scripts and builds an Android debug APK.

## Licensing and attribution

See THIRD_PARTY_NOTICES.md. The public LTX route uses Lightricks' hosted Space and its model terms; the LongCat route uses the pinned official Meituan source. Check the applicable model license before commercial use.
