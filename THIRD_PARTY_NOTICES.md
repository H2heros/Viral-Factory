# Third-party notices

## Meituan LongCat-Video

- Upstream repository: https://github.com/meituan-longcat/LongCat-Video
- Integrated as a Git submodule at `engine/LongCat-Video`.
- Pinned upstream revision: `58eb336edc5c8c63389838727e40b8c18434e54e`.
- Upstream code is distributed under the MIT License. The upstream repository contains its own `LICENSE` file; keep that file and the copyright notice with any redistributed source.
- The upstream model card states that LongCat-Video weights are also released under MIT. We do not commit model weights to this repository; they are downloaded separately from the official Hugging Face model page.
- The MIT grant does not grant rights to Meituan trademarks or patents. Do not imply endorsement or use the Meituan name as a Viral Factory brand.

## Other dependencies

The backend pins Python package versions in `backend/requirements.txt`. The GPU environment additionally installs dependencies from the pinned LongCat submodule. Review the licenses and notices of all transitive packages, model weights, voice assets, fonts, and any future media assets before redistributing a packaged build.

## Viral Factory code

This repository does not yet declare a project-wide license for original Viral Factory code. The upstream LongCat license applies only to the upstream components it covers; it does not automatically license the rest of this repository.

## stable-diffusion.cpp Android video runtime

- Upstream repository: https://github.com/leejet/stable-diffusion.cpp
- Pinned as a Git submodule at `engine/wan/stable-diffusion.cpp`, revision `e31a86ce9110b11a98bd5990c329093244c2d1e3`.
- Upstream code is MIT-licensed. Preserve its `LICENSE` file and copyright notice with redistributed source and binaries.
- This is a separate inference engine from the Meituan LongCat submodule.

## Wan2.1 mobile model pack

- Base generator: Wan-AI/Wan2.1-T2V-1.3B, Apache License 2.0.
- Quantized generator and companion pack: off-grid-ai/Wan2.1-T2V-1.3B-GGUF and off-grid-ai/Video-Companions-GGUF.
- The model pack contains the calibrated Q4_K_S generator, UMT5-XXL Q4_K_M text encoder and Wan 2.1 VAE. Model weights are not committed to this repository; they are downloaded separately and verified against `engine/wan/MODEL_PACK_LOCK.json`.
- Attribution: Wan team (Alibaba); UMT5-XXL by Google, GGUF conversion by city96; Wan VAE repackaged by Comfy-Org; quantization and calibrated Q4 conversion by Off Grid AI.
- The listed model files are distributed under Apache-2.0 according to their source model cards. Retain the original notices and license terms.

## Qualcomm MobileWan research

MobileWan is evaluated only as a future research candidate. No MobileWan source code or model weights are currently integrated into Viral Factory. Its published mobile acceleration target is Qualcomm Snapdragon hardware; do not imply support on MediaTek.
