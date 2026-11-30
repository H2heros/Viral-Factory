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
