# Wan2.1 mobile engine track

This directory contains a pinned `stable-diffusion.cpp` Git submodule for an offline Android video-generation experiment.

## Pinned runtime

- Repository: https://github.com/leejet/stable-diffusion.cpp
- Revision: `e31a86ce9110b11a98bd5990c329093244c2d1e3`
- Runtime code license: MIT (retain upstream `LICENSE` and copyright notices)
- Intended target: Android arm64, Vulkan, with CPU fallback for text encoder/VAE where possible
- State: source pinned; Android runtime build and Xiaomi compatibility are not yet proven

Initialize it with:

```sh
git submodule update --init --recursive engine/wan/stable-diffusion.cpp
```

## Model pack selected for the first offline proof

Use the calibrated Q4_K Wan2.1 T2V 1.3B generator, UMT5-XXL Q4_K_M encoder and Wan 2.1 VAE. The full pack is approximately 4.725 GB. See `MODEL_PACK_LOCK.json` for pinned filenames, sizes and SHA-256 checksums.

Model files are downloaded separately from the APK and verified before activation. They are not committed to Git and must never be silently fetched on mobile data.

- Generator: https://huggingface.co/off-grid-ai/Wan2.1-T2V-1.3B-GGUF
- Companion files: https://huggingface.co/off-grid-ai/Video-Companions-GGUF
- Base model license: Apache-2.0
- Runtime license: MIT

## Quality settings

The first target profile is intentionally conservative: 416×240, 8 FPS, 17 frames (~2.0 seconds), Euler, CFG 6, flow shift 8, 8 sampling steps, non-empty upstream negative prompt, disk-backed parameters, tiled VAE. The exact settings must be checked against the pinned CLI help before invocation.

Do not claim 480p, 720p, longer duration, Vulkan acceleration, or production quality until a real render is completed on the Xiaomi 15T Pro and inspected.

## Why this is not yet the final high-end engine

The best recent mobile research candidate we found is Qualcomm MobileWan 5B, but its published optimized path targets Snapdragon 8 Gen 5 hardware and is not a drop-in MediaTek implementation. The 1.3B Wan2.1 path is the practical offline baseline; it will be compared against the LTX-2.5 reference and improved only where real device tests support it.

The Xiaomi 15T Pro has a MediaTek Dimensity 9400+ and Immortalis-G925 GPU. The Vulkan probe in `android-native/` records the actual GPU and driver. Device enumeration alone does not establish that all diffusion shaders are correct: a smoke render and numerical/output checks are mandatory.

## Long-form video

Long projects are assembled from bounded, independently generated segments. Use image conditioning from the previous segment's final frame only if the selected pipeline supports it. Segment concatenation alone does not preserve identity or scene continuity. "No provider quota" does not mean infinite phone compute, battery, storage or thermal capacity.
