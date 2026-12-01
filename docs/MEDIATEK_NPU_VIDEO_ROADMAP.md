# Viral Factory — MediaTek on-device video plan

Status: research-backed implementation plan, not a claim that NPU video inference already works.

Target device: Xiaomi 15T Pro, MediaTek Dimensity 9400+, Immortalis-G925 GPU, 12 GB RAM.
Primary product constraint: private, local inference with no paid API, no credits, no hosted GPU dependency, and no public deployment before real-device validation.

## Executive decision

Do not treat the current Wan2.1 + stable-diffusion.cpp Vulkan path as the final mobile architecture. It is a useful baseline and a way to validate the APK, but it does not use the MediaTek NPU. The app must separately detect and benchmark CPU, GPU/Vulkan, and NPU/NeuroPilot execution.

Build this in stages:
1. Make the current APK/runtime invocation reliable and observable.
2. Identify the actual NPU devices exposed by this exact Xiaomi firmware and verify third-party-app access.
3. Prove NPU execution with small LiteRT/NeuroPilot test graphs, recording the selected accelerator and timings.
4. Port only supported video-model subgraphs to the NPU; keep GPU/CPU fallback for unsupported operators.
5. Benchmark a mobile-designed video model, not just a desktop model with quantization.
6. Expose actual per-stage hardware use and performance in Viral Factory.

## Research findings and constraints

### Target hardware

Xiaomi's official 15T Pro specification identifies Dimensity 9400+, Immortalis-G925 MC12, NPU 890 and 12 GB LPDDR5X. The exact phone is therefore not a Snapdragon target.

The MediaTek NeuroPilot documentation describes Android deployment paths through TFLite Shim + Neuron Delegate, TFLite Shim + NNAPI, and Neuron Adapter. It explicitly warns that supported operations vary by SoC and model structure. Some model operators may not be accelerated even when the device has an NPU.

Google's current LiteRT MediaTek page lists Dimensity 9400 (MT6991), among other chips, and describes NeuroPilot-backed NPU execution. The page does not explicitly name the 9400+ marketing SKU. We must confirm that the Xiaomi 15T Pro firmware exposes a compatible NeuroPilot device/runtime; do not infer this from the family name alone.

ExecuTorch's MediaTek backend documentation names Dimensity 9300 and 9400 and requires the NeuroPilot Express SDK. This is a credible second integration route, but it is not a drop-in backend for arbitrary PyTorch video pipelines.

### Mobile video research — what is and is not transferable

- **SnapGen-V (CVPR 2025):** 0.6B parameters, four denoising steps, reported 5-second video in 4.12 seconds on iPhone 16 Pro Max. The published target is iOS/Core ML; this is evidence that mobile-specific architecture and training can work, not an Android/MediaTek binary we can simply install.
- **Mobile Video Diffusion / MobileVD (ICCV 2025):** reports 14-frame 512×256 latents in 1.7 seconds on Xiaomi 14 Pro. The reported number is latent generation, not a complete decoded MP4. It is image-to-video and its mobile implementation is not a ready-made Dimensity 9400+ Android app. Useful as a low-compute research baseline.
- **On-device Sora / MOVD:** introduces token merging, fewer denoising steps and chunked/dynamic model loading. Its published application path is iPhone/Core ML and requires Apple tooling. Reuse algorithmic ideas only after checking implementation and license; do not assume the iOS app can be ported directly.
- **MobileWan (2026):** the strongest current text-to-video candidate found. It adapts Wan2.2-5B using recurrent hybrid attention, attention-head pruning and 3-step distillation. It reports 5 seconds at 480×832 and 16 FPS in 20–80 seconds on Snapdragon 8 Gen 5 NPU, depending on quantization. Its published sampling stack is Python/PyTorch/CUDA-oriented and its benchmark is explicitly Snapdragon 8 Gen 5. This is NOT evidence that it already runs on the Dimensity 9400+. It is a high-value porting target, but requires operator mapping, runtime integration and device benchmarks. Its optimized video decoder is not released with the model card; its sampler uses the original Wan2.2 decoder.
- **Current Viral Factory Wan2.1 1.3B Q4 path:** a desktop-derived GGUF runtime using Vulkan for diffusion and CPU for text encoder/VAE. It does not currently invoke the MediaTek NPU. It remains a baseline, not the desired final engine.

## Integration architecture

### A. Hardware discovery and truthfulness

Add a native diagnostic report containing:
- Android build, SoC/board and supported ABI;
- Vulkan physical-device name, driver, API version, compute queues and reported heaps;
- Android NNAPI / LiteRT available accelerator devices and device names;
- NeuroPilot/Neuron delegate availability and runtime/library versions when accessible;
- memory available before/after model load, thermal state, elapsed time and peak memory where measurable.

Never label a run "NPU accelerated" merely because an NPU exists. Record the execution provider selected for each model partition and whether unsupported nodes fell back to CPU/GPU.

### B. NPU proof before video port

Create a tiny, permissively licensed TFLite/LiteRT benchmark app and test:
1. CPU-only reference;
2. GPU delegate if exposed;
3. MediaTek Neuron delegate / LiteRT NPU route;
4. NNAPI as a fallback diagnostic, not assumed to be the fastest route.

Use representative operations from video diffusion: convolution, normalization, matrix multiplication, attention-like projections, activation, reshape/transpose and quantized linear layers. Report unsupported operations and partition boundaries. Run warm-up plus repeated timed iterations and compare outputs to CPU within explicit tolerances.

Access to the NeuroPilot Express SDK may require registration/download from MediaTek. Keep vendor SDK binaries out of the public repository unless redistribution is explicitly permitted. Build CI must still pass without proprietary SDK files; use a documented optional SDK path and clear skip status.

### C. Video model port strategy

Preferred candidate order:
1. **MobileWan** as the high-quality text-to-video research target, but first test whether its recurrent attention and quantized linear layers can be mapped to the 9400+ NPU. Porting the whole CUDA/PyTorch stack is not the plan.
2. **MobileVD** as a smaller image-to-video/latent benchmark if its checkpoints and code are available under compatible terms; treat decode and full MP4 generation as separate measured stages.
3. **Wan2.1 1.3B Vulkan** as the existing fallback while NPU work proceeds.

Do not attempt to convert a full 5B model blindly to TFLite. First export one small block, compile it with the MediaTek toolchain, run it on-device, and validate numerics. Then scale to the full transformer. Unsupported attention, dynamic shapes, custom kernels, or memory layouts may require custom operators or GPU fallback.

### D. Runtime design

Use a hybrid scheduler:
- NPU for operators that compile and run correctly and efficiently;
- Vulkan GPU for spatial/temporal operators unsupported or slower on NPU;
- CPU for small control, tokenizer/text tasks and safe fallback;
- chunked inference and streaming decode to cap peak RAM;
- model paging only where supported and measured, not as an assumed solution.

The UI must show the hardware actually used (e.g. "DiT: NPU + GPU fallback; T5: CPU; VAE: GPU"), not a generic "AI chip active" badge.

## Acceptance gates

Do not call the project stable until all gates pass on the actual Xiaomi 15T Pro:

1. **APK reliability:** install/update, model download/resume/hash verification, app lifecycle, foreground execution and output saving work without crashes.
2. **Runtime parse smoke test:** exact CLI command is validated against the pinned source; help/unsupported options fail in CI before phone testing.
3. **Hardware truth test:** Vulkan GPU and NPU device discovery are captured from the phone; the NPU benchmark confirms actual NPU execution, not CPU fallback.
4. **Model smoke test:** produce a valid short video, verify file signature/codec/duration/frame count and inspect the rendered frames.
5. **Stability:** repeat at least three generations; log memory, temperature, throttling, elapsed time and failures; no UI freeze or silent process death.
6. **Quality/performance:** compare output quality and end-to-end time at fixed prompts/settings against a hosted reference; publish measured settings and limitations.
7. **Offline test:** after model download, disable network and complete generation successfully.

Initial target: one 2-second low-resolution video as a smoke test. Increase resolution, frames and duration only after each gate passes. No claim of unlimited high-quality generation until sustained device tests prove it.

## References

- Xiaomi 15T Pro official specifications: https://www.mi.com/global/product/xiaomi-15t-pro/specs/
- MediaTek NeuroPilot overview: https://neuropilot.mediatek.io/
- MediaTek Android development and deployment guide: https://developer.mediatek.com/ai/6423c916c612745b3a4baa2d.html
- Google LiteRT MediaTek NPU guide: https://developers.google.cn/edge/litert/next/mediatek
- PyTorch ExecuTorch MediaTek backend: https://docs.pytorch.org/executorch/stable/android-mediatek.html
- SnapGen-V CVPR 2025: https://openaccess.thecvf.com/content/CVPR2025/html/Wu_SnapGen-V_Generating_a_Five-Second_Video_within_Five_Seconds_on_a_CVPR_2025_paper.html
- Mobile Video Diffusion ICCV 2025: https://openaccess.thecvf.com/content/ICCV2025/html/Yahia_Mobile_Video_Diffusion_ICCV_2025_paper.html
- On-device Sora repository: https://github.com/eai-lab/On-device-Sora
- MobileWan code: https://github.com/Qualcomm-AI-research/MobileWan
- MobileWan model card: https://huggingface.co/Qualcomm-AI-Research/mobilewan
