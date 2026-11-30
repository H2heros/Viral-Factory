# LongCat one-shot worker adapter

This is the first inference adapter for the official LongCat-Video submodule. It imports the upstream pipeline at runtime; it does not copy or modify upstream source.

## Prerequisites

- Linux with a compatible NVIDIA GPU, CUDA driver/runtime, and enough VRAM for the selected LongCat checkpoint.
- Python environment compatible with the upstream pinned revision.
- Initialize the submodule: `git submodule update --init --recursive`.
- Download official model checkpoints separately. The checkpoint directory must contain `tokenizer/`, `text_encoder/`, `vae/`, `scheduler/`, and `dit/`.
- Install the upstream `engine/LongCat-Video/requirements.txt` in a dedicated environment, following the official upstream instructions.

The upstream demo uses PyTorch distributed/NCCL, BF16 model components, 480p output, 93 frames and 50 inference steps. This adapter currently supports one visible GPU and uses those conservative upstream demo settings. Actual VRAM fit and runtime must be measured on the target machine.

## Run one inference

From the repository root, create a request file:

```json
{"prompt":"A cinematic aerial shot of a small sailboat crossing a calm turquoise sea at sunrise","seed":42}
```

Then run:

```bash
torchrun --standalone --nnodes=1 --nproc_per_node=1 \
  backend/worker/longcat_inference.py \
  --source-dir engine/LongCat-Video \
  --checkpoint-dir weights/LongCat-Video \
  --request-json request.json \
  --output-file outputs/first-test.mp4
```

The script exits with a clear error if source, checkpoint components, CUDA, or request data are missing. It prints `VIDEO_OUTPUT=...` only after a non-empty MP4 is written.

## Limitations

- This is a one-shot GPU inference adapter, not yet a continuously running queue worker.
- It does not upload output files or call the API's worker completion endpoint.
- It currently emits the upstream demo's 93-frame 480p clip; the API duration field is not yet mapped to arbitrary frame counts.
- No generation has been claimed as tested in this repository until a compatible GPU run produces and validates an MP4.
- Do not expose a worker machine or worker secret to untrusted clients.
