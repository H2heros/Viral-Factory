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
- **MobileWan 5B is the high-quality mobile research target**, not the first implementation target. Qualcomm reports 5-second 480×832 video at 16 FPS and a VBench total of 83.79, with 20–80 second end-to-end latency depending on quantization, on Snapdragon 8 Gen 5 hardware. The released code is a Python/PyTorch research sampler; the published mobile acceleration path is Snapdragon-specific. It is not a drop-in Android runtime for Dimensity 9400+.
- Qualcomm Neodragon and Hexagon/QNN-only engines must not be assumed to run on MediaTek.
- The Xiaomi 15T Pro is not automatically disqualified from generic Vulkan compute, but Vulkan device detection is not proof that the required ggml compute shaders are numerically correct or stable on its Immortalis driver. Some 2026 Android/Mali reports document Vulkan driver or ggml issues; therefore the app must run a real backend smoke test before selecting Vulkan for video generation.
- The native diagnostic added to Viral Factory records the actual Vulkan physical-device name, API/driver versions, compute queue, heap information, RAM, storage, and thermal state. It is a capability probe only, not a model compatibility result.

## First local-engine candidate to investigate

**Wan2.1 T2V 1.3B through a Vulkan-capable Android native runtime** is the first executable baseline to test on a non-Snapdragon Android phone. A public Android implementation has demonstrated this model locally on a Galaxy S24 using a quantized 4.73 GB model pack, at a conservative 416×240 and 8 FPS. Its reported quality fixes include the upstream flow-shift value, a non-empty negative prompt, and a higher-quality Q4 text encoder. This is a verified implementation on that Samsung device, not a compatibility guarantee for the Xiaomi.

A public implementation called Quartz documents an Android arm64 Vulkan build and describes a separate Wan2.1 T2V 1.3B engine running locally on a Galaxy S24 Vulkan GPU. Its README also makes clear that the Wan engine is a separate native C++/stable-diffusion.cpp-based binary, not the Quartz Rust image/LLM runtime. This is evidence that a Vulkan phone path exists, not proof of compatibility or acceptable speed on the Dimensity 9400+. The Wan2.1 T2V 1.3B model card declares Apache 2.0 and the upstream project lists 480p support for this variant. The native runtime/weights conversion and performance on this exact MediaTek GPU still need hands-on validation.

Candidate references:
- https://github.com/SaientAI/saient-quartz
- https://github.com/leejet/stable-diffusion.cpp
- https://github.com/Wan-Video/Wan2.1

Before adopting any code, inspect and pin the exact Wan engine fork/commit, its Android build flags, model conversion requirements, and all third-party notices. Do not copy Saient branding or assume its mobile app source is open.

## Quality strategy

1. **Quality reference:** keep the already-working public LTX-2.5 demo as a comparison reference only. It is hosted and quota-limited; it must never be represented as local or unlimited.
2. **Best mobile research target:** evaluate MobileWan 5B as a future high-fidelity path. Its reported 83.79 VBench score and 480×832 / 16 FPS output are substantially more attractive than a generic 1.3B model, but its Snapdragon-specific runtime cannot be dropped onto this MediaTek handset. A MediaTek port would be a separate research project.
3. **First offline proof:** use Wan2.1 T2V 1.3B Q4 GGUF with the matching UMT5-XXL Q4_K_M encoder and Wan VAE through the pinned stable-diffusion.cpp runtime. The complete model pack is about 4.725 GB on disk. The known mobile configuration is deliberately conservative (416×240, 8 FPS); it is a baseline, not the final quality target.
4. **Do not try to squeeze LTX-2.5 22B onto this phone.** Even heavily quantized transformer files are roughly 12.6–15.7 GB, before the separate text encoder, VAE, runtime memory, and Android itself. That is not a realistic 12 GB handset target.
5. **Improve after the first real render:** compare Q4 calibrated versus Q8 only if memory permits, test 480p output, evaluate a mobile-compatible spatial upscaler, and tune sampler settings against a fixed prompt/seed suite. Preserve source clips and never upscale a failed render as if it were native detail.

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
