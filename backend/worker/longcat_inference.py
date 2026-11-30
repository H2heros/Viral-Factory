"""One-shot LongCat text-to-video inference adapter.

Run with torchrun (one process / one GPU for the first proof of concept).
The upstream LongCat source remains an untouched Git submodule.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


NEGATIVE_PROMPT = (
    "overexposed, static, blurred details, subtitles, paintings, low quality, "
    "JPEG artifacts, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background"
)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--checkpoint-dir", required=True, type=Path)
    parser.add_argument("--request-json", required=True, type=Path)
    parser.add_argument("--output-file", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source_dir = args.source_dir.resolve()
    checkpoint_dir = args.checkpoint_dir.resolve()
    request_file = args.request_json.resolve()
    output_file = args.output_file.resolve()

    if not source_dir.is_dir() or not (source_dir / "longcat_video").is_dir():
        raise SystemExit("LongCat source directory is missing or invalid.")
    if not checkpoint_dir.is_dir():
        raise SystemExit("LongCat checkpoint directory is missing.")
    for component in ("tokenizer", "text_encoder", "vae", "scheduler", "dit"):
        if not (checkpoint_dir / component).is_dir():
            raise SystemExit(f"Checkpoint component is missing: {component}")
    if not request_file.is_file():
        raise SystemExit("Request JSON file does not exist.")

    try:
        request = json.loads(request_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Cannot read request JSON: {exc}") from exc
    prompt = request.get("prompt") if isinstance(request, dict) else None
    if not isinstance(prompt, str) or not 8 <= len(prompt.strip()) <= 4000:
        raise SystemExit("Request prompt must contain between 8 and 4000 characters.")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(source_dir))

    # Heavy upstream imports happen only on the opted-in GPU worker.
    import datetime
    import numpy as np
    import torch
    import torch.distributed as dist
    from transformers import AutoTokenizer, UMT5EncoderModel
    from torchvision.io import write_video
    from longcat_video.pipeline_longcat_video import LongCatVideoPipeline
    from longcat_video.modules.scheduling_flow_match_euler_discrete import (
        FlowMatchEulerDiscreteScheduler,
    )
    from longcat_video.modules.autoencoder_kl_wan import AutoencoderKLWan
    from longcat_video.modules.longcat_video_dit import LongCatVideoTransformer3DModel
    from longcat_video.context_parallel import context_parallel_util
    from longcat_video.context_parallel.context_parallel_util import init_context_parallel

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU is required; CPU generation is not supported.")
    if torch.cuda.device_count() != 1:
        raise SystemExit("First adapter version requires exactly one visible GPU.")

    initialized_here = False
    if not dist.is_initialized():
        if "RANK" not in os.environ or "WORLD_SIZE" not in os.environ:
            raise SystemExit(
                "Launch this adapter with torchrun --standalone --nproc_per_node=1."
            )
        dist.init_process_group(
            backend="nccl", timeout=datetime.timedelta(minutes=90)
        )
        initialized_here = True

    try:
        rank = int(os.environ["RANK"])
        local_rank = rank % torch.cuda.device_count()
        torch.cuda.set_device(local_rank)
        world_size = dist.get_world_size()
        init_context_parallel(
            context_parallel_size=1, global_rank=dist.get_rank(),
            world_size=world_size,
        )
        cp_split_hw = context_parallel_util.get_optimal_split(
            context_parallel_util.get_cp_size()
        )

        tokenizer = AutoTokenizer.from_pretrained(
            str(checkpoint_dir), subfolder="tokenizer", torch_dtype=torch.bfloat16
        )
        text_encoder = UMT5EncoderModel.from_pretrained(
            str(checkpoint_dir), subfolder="text_encoder", torch_dtype=torch.bfloat16
        )
        vae = AutoencoderKLWan.from_pretrained(
            str(checkpoint_dir), subfolder="vae", torch_dtype=torch.bfloat16
        )
        scheduler = FlowMatchEulerDiscreteScheduler.from_pretrained(
            str(checkpoint_dir), subfolder="scheduler", torch_dtype=torch.bfloat16
        )
        dit = LongCatVideoTransformer3DModel.from_pretrained(
            str(checkpoint_dir), subfolder="dit", cp_split_hw=cp_split_hw,
            torch_dtype=torch.bfloat16,
        )
        pipe = LongCatVideoPipeline(
            tokenizer=tokenizer, text_encoder=text_encoder,
            vae=vae, scheduler=scheduler, dit=dit,
        )
        pipe.to(local_rank)
        generator = torch.Generator(device=local_rank).manual_seed(
            int(request.get("seed", 42)) + rank
        )
        frames = pipe.generate_t2v(
            prompt=prompt.strip(),
            negative_prompt=NEGATIVE_PROMPT,
            height=480,
            width=832,
            num_frames=93,
            num_inference_steps=50,
            guidance_scale=4.0,
            generator=generator,
        )[0]

        if rank == 0:
            video = torch.from_numpy(np.asarray(frames))
            video = (video * 255).clamp(0, 255).to(torch.uint8).cpu()
            write_video(
                str(output_file), video, fps=15, video_codec="libx264",
                options={"crf": "18"},
            )
            if not output_file.is_file() or output_file.stat().st_size == 0:
                raise RuntimeError("LongCat returned without a valid output MP4.")
            print(f"VIDEO_OUTPUT={output_file}")
        if dist.is_initialized():
            dist.barrier()
    finally:
        if initialized_here and dist.is_initialized():
            dist.destroy_process_group()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
