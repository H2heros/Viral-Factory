# Video engine integration

## Linked upstream engine

The official [Meituan LongCat-Video](https://github.com/meituan-longcat/LongCat-Video) project is linked here as a Git submodule:

- Path: `engine/LongCat-Video`
- Upstream: `https://github.com/meituan-longcat/LongCat-Video.git`
- Pinned upstream commit: `58eb336edc5c8c63389838727e40b8c18434e54e` (main as checked on 2026-11-30)

The upstream code has not been copied, rewritten, or modified by Viral Factory. To retrieve it, clone Viral Factory with `--recurse-submodules`, or run `git submodule update --init --recursive`.

## License and attribution

The upstream repository contains an MIT LICENSE with copyright notice "Copyright (c) 2025 Meituan". The upstream model card states that the LongCat-Video model weights are released under MIT. Keep the upstream license and copyright notice with redistributed copies or substantial portions.

The upstream model card also notes that the MIT grant does not provide rights to Meituan trademarks or patents. Review dependency licenses and the current upstream notices before commercial distribution.

## Model weights

The Git submodule contains source repository history and files, **not the large model checkpoints**. The official README provides separate Hugging Face download instructions. Weights must not be committed to this Git repository; document the exact model revision, download source, and checksums for any tested deployment.

Official model: https://huggingface.co/meituan-longcat/LongCat-Video

## Integration status

- [x] Official upstream repository linked as a Git submodule.
- [x] Upstream commit pinned.
- [x] Upstream license and separate weight-download requirement documented.
- [ ] Model weights downloaded to a suitable GPU environment.
- [ ] Official inference example installed and executed.
- [ ] Hardware, latency, memory, and output quality measured.
- [ ] Thin Viral Factory adapter implemented and tested.

No claim is made that generation is currently working. The remaining items require a compatible GPU environment and a real execution test.
