# On-device video generation — Viral Factory

## Decision

Move toward a **native Android video-generation engine** so generation can run on the user's own phone, offline, without Hugging Face ZeroGPU quotas or a per-generation cloud bill.

Do not describe this as unlimited compute: the phone still has finite RAM, storage, battery, thermal headroom, and generation speed. The goal is **no provider-imposed generation quota** and no mandatory remote GPU.

## What the current test proved

- The LTX-2.5 public Hugging Face Space can produce a high-quality clip from the Viral Factory Android client.
- This is a hosted inference path. The phone sends the prompt and receives a video; it does not run LTX-2.5 locally.
- The anonymous hosted path remains quota- and queue-limited. It is useful as a quality reference and temporary fallback, not the long-term unlimited engine.

## Hardware target: Xiaomi 15T Pro

The user's Xiaomi 15T Pro is officially specified with MediaTek Dimensity 9400+, Immortalis-G925 MC12 GPU, NPU 890, and 12 GB LPDDR5X RAM. This is **not** a Qualcomm Snapdragon / Hexagon device. The device does expose a capable GPU, but the actual Vulkan driver, extensions, memory budget, and sustained thermal performance must be probed on the handset before selecting an engine.

That distinction matters:
- Qualcomm MobileWan is a promising 5B mobile video research result (5 seconds, 480x832, 16 FPS in its Snapdragon 8 Gen 5 target configuration), but its released sampler is a Python/PyTorch pipeline and its published target is Snapdragon hardware. It is not a drop-in Android runtime for Dimensity 9400+.
- Qualcomm Neodragon is also Snapdragon-oriented and must not be assumed to run on MediaTek.
- Do not integrate a Qualcomm QNN/Hexagon-only engine into this handset path.

## First local-engine candidate to investigate

**Wan2.1 T2V 1.3B through a Vulkan-capable Android native runtime** is the most plausible open path to test on a non-Snapdragon Android phone.

A public implementation called Quartz documents an Android arm64 Vulkan build and describes a separate Wan2.1 T2V 1.3B engine running locally on a Galaxy S24 Vulkan GPU. Its README also makes clear that the Wan engine is a separate native C++/stable-diffusion.cpp-based binary, not the Quartz Rust image/LLM runtime. This is evidence that a Vulkan phone path exists, not proof of compatibility or acceptable speed on the Dimensity 9400+. The Wan2.1 T2V 1.3B model card declares Apache 2.0 and the upstream project lists 480p support for this variant. The native runtime/weights conversion and performance on this exact MediaTek GPU still need hands-on validation.

Candidate references:
- https://github.com/SaientAI/saient-quartz
- https://github.com/leejet/stable-diffusion.cpp
- https://github.com/Wan-Video/Wan2.1

Before adopting any code, inspect and pin the exact Wan engine fork/commit, its Android build flags, model conversion requirements, and all third-party notices. Do not copy Saient branding or assume its mobile app source is open.

## Proposed architecture

1. **Keep the current LTX-2.5 hosted adapter** as an optional quality/demo path. Make its remote nature and quota visible; never silently charge or fall back to a paid API.
2. **Add a native Android inference service** behind a provider interface. The Web/PWA UI sends a job to the Capacitor native bridge; Kotlin supervises a bundled arm64 Vulkan engine process/library and streams progress.
3. **Download model weights only on explicit user action** over Wi-Fi, show required storage, license, model version, and SHA-256. Do not bundle multi-gigabyte weights in the APK.
4. **Probe device capability before enabling local generation**: Android API, ABI, Vulkan version/extensions, GPU vendor/renderer, available RAM/storage, and thermal state. Never assume a GPU from the marketing name.
5. **Start with a short local proof**: text-to-video, one prompt, fixed seed, low-risk resolution/frame count, MP4 encoded with Android MediaCodec. Record peak memory, wall-clock time, battery drain, thermal throttling, and whether the app survives background/foreground transitions.
6. **Only after a successful local proof**, add clip continuation: generate sequential segments, use the previous segment's final frame as the next image-conditioning input if the chosen model/runtime supports it, then join segments with FFmpeg or Media3. Continuity must be measured; concatenation alone does not guarantee a coherent long video.
7. **Use the phone for finishing work** even when a remote model is selected: MP4 muxing, audio mixing, captions, trimming, thumbnails, and export. These are much more realistic mobile workloads than running a 22B video model.

## Acceptance gates (no public deployment)

- [ ] Verify the exact upstream license and model-weight license for the selected Wan checkpoint.
- [ ] Build the native arm64 Vulkan runtime reproducibly in CI.
- [ ] Run a real generation on the Xiaomi 15T Pro; emulator success is insufficient.
- [ ] Confirm no network traffic is needed after model download (airplane-mode test).
- [ ] Confirm MP4 playback/export and no silent fallback to a remote service.
- [ ] Measure memory, time, battery, and thermal throttling over at least three consecutive generations.
- [ ] Test a second segment conditioned on the first segment's final frame before advertising long-form video.
- [ ] Keep public deployment disabled until these gates pass.

## Important quality and duration trade-off

A 1.3B local model is not expected to match the visual quality of the hosted LTX-2.5 result. The purpose of this first candidate is to establish a genuine, offline, quota-free generation path on the actual MediaTek handset. If quality is insufficient, keep the native engine modular and evaluate a larger or distilled model only when its Android/Vulkan support and memory requirements are demonstrated.

"Unlimited duration" should mean **no fixed provider clip quota**: create a long project from multiple bounded segments. It cannot mean unlimited quality, unlimited speed, or infinite compute on a phone.
