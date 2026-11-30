# Viral Factory — offline video quality strategy

## Product contract

- No paid inference API, credit system, subscription, or provider-side generation quota.
- Model weights are downloaded once from their published source, with license and SHA-256 recorded.
- Inference and post-processing run locally on the Android device whenever the selected runtime supports the device.
- The app must disclose storage, heat, battery, memory, and generation-time constraints. "Unlimited" means no provider quota, not unlimited physical resources.
- Do not silently fall back to a hosted generator.

## Selected architecture

### Tier 1 — shipping baseline

Keep the pinned Wan2.1 T2V 1.3B Q4 path as the first fully offline target. It is the only candidate already represented by the app's current GGUF model-pack and native stable-diffusion.cpp integration. It is a baseline, not a claim of final quality. The Android arm64/Vulkan build and a real Xiaomi render remain acceptance gates.

### Tier 2 — quality research target

Evaluate Qualcomm AI Research MobileWan (Wan2.2-derived 5B) as a separate experimental engine. Its paper reports 5 seconds at 480x832 and 16 FPS on Snapdragon 8 Gen 5, but the released sampler is Python/PyTorch-oriented and the published mobile target is Snapdragon-specific. It is not a ready-made Android/MediaTek runtime. Do not select it as the default until a legal, reproducible port passes a real render on the Dimensity 9400+/Immortalis-G925 device.

Official sources:
- https://qualcomm-ai-research.github.io/MobileWan/
- https://github.com/Qualcomm-AI-research/MobileWan
- https://huggingface.co/Qualcomm-AI-Research/mobilewan

### Tier 3 — local finishing

Evaluate independent on-device post-processing components behind capability checks:
- RIFE/ncnn Vulkan for optional frame interpolation.
- Real-ESRGAN/ncnn Vulkan for optional spatial upscaling.
- FFmpeg for local muxing, scene concatenation, audio, and export.

These are enhancement stages, not substitutes for native detail or temporal consistency. Keep them optional until Android arm64 builds, licenses, memory use, thermal behavior, and visual artifacts are tested on the target phone. Never upscale/interpolate automatically if it makes the result worse.

## Duration strategy

Do not pretend a 60-second diffusion render is a single native model pass. Build longer projects from short scenes, each with a prompt, seed, reference image/frame when supported, and transition metadata. Preserve continuity using the previous scene's final frame only where the chosen image-to-video model genuinely supports it. Expose scene-level regeneration and allow users to replace one failed scene without rerendering the whole project.

Initial acceptance targets:
1. Build and launch the Android app with the native engine bundled.
2. Run an offline smoke render and inspect the MP4/WebM output.
3. Record peak memory, elapsed time, device temperature, battery drain, and failures.
4. Only then raise resolution, frame rate, frame count, or sampling steps one variable at a time.
5. Compare quality against the hosted LTX-2.5 reference without depending on it for production.

## Decision rule

A candidate becomes the default only after it:
- runs offline on the target MediaTek device;
- completes repeatable renders without crashes or thermal shutdown;
- improves judged visual quality at a useful speed;
- fits available storage and memory;
- has compatible redistribution/commercial-use terms for the intended app.

Until then, Wan2.1 remains the offline fallback and MobileWan remains the leading research candidate, not a promised capability.
