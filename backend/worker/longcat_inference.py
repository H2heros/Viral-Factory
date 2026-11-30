"""One-shot LongCat text-to-video inference adapter for one or more CUDA GPUs on one host."""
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
    parser.add_argument("--context-parallel-size", type=int, default=1)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source_dir, checkpoint_dir = args.source_dir.resolve(), args.checkpoint_dir.resolve()
    request_file, output_file = args.request_json.resolve(), args.output_file.resolve()
    if not source_dir.is_dir() or not (source_dir / "longcat_video").is_dir():
        raise SystemExit("LongCat source directory is missing or invalid.")
    if not checkpoint_dir.is_dir():
        raise SystemExit("LongCat checkpoint directory is missing.")
    for component in ("tokenizer", "text_encoder", "vae", "scheduler", "dit"):
        if not (checkpoint_dir / component).is_dir():
            raise SystemExit(f"Checkpoint component is missing: {component}")
    try:
        request = json.loads(request_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Cannot read request JSON: {exc}") from exc
    if not isinstance(request, dict):
        raise SystemExit("Request must be a JSON object.")
    prompt = request.get("prompt")
    if not isinstance(prompt, str) or not 8 <= len(prompt.strip()) <= 4000:
        raise SystemExit("Prompt must contain between 8 and 4000 characters.")
    negative_prompt = request.get("negative_prompt", NEGATIVE_PROMPT)
    if not isinstance(negative_prompt, str) or len(negative_prompt) > 1500:
        raise SystemExit("negative_prompt must be a string of at most 1500 characters.")
    if not negative_prompt.strip():
        negative_prompt = NEGATIVE_PROMPT
    duration = request.get("duration_seconds", 6)
    if not isinstance(duration, int) or not 3 <= duration <= 9:
        raise SystemExit("duration_seconds must be an integer from 3 to 9.")
    if request.get("resolution", "480p") != "480p":
        raise SystemExit("This first GPU adapter supports 480p only.")
    ratio = request.get("aspect_ratio", "9:16")
    dimensions = {"9:16": (832, 480), "16:9": (480, 832), "1:1": (640, 640)}
    if ratio not in dimensions:
        raise SystemExit("aspect_ratio must be 9:16, 16:9, or 1:1.")
    height, width = dimensions[ratio]
    # LongCat uses temporal lengths of 4n+1; 15 fps keeps clips close to requested duration.
    num_frames = 4 * round((duration * 15 - 1) / 4) + 1
    output_file.parent.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(source_dir))

    import datetime
    import numpy as np
    import torch
    import torch.distributed as dist
    from transformers import AutoTokenizer, UMT5EncoderModel
    from torchvision.io import write_video
    from longcat_video.pipeline_longcat_video import LongCatVideoPipeline
    from longcat_video.modules.scheduling_flow_match_euler_discrete import FlowMatchEulerDiscreteScheduler
    from longcat_video.modules.autoencoder_kl_wan import AutoencoderKLWan
    from longcat_video.modules.longcat_video_dit import LongCatVideoTransformer3DModel
    from longcat_video.context_parallel import context_parallel_util
    from longcat_video.context_parallel.context_parallel_util import init_context_parallel

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU is required; CPU generation is not supported.")
    gpu_count = torch.cuda.device_count()
    if args.context_parallel_size < 1 or gpu_count != args.context_parallel_size:
        raise SystemExit(
            f"Expected {args.context_parallel_size} visible GPUs, found {gpu_count}."
        )
    if not torch.cuda.is_bf16_supported():
        raise SystemExit("The selected GPU does not support BF16 required by this checkpoint.")
    if "RANK" not in os.environ or "WORLD_SIZE" not in os.environ:
        raise SystemExit("Launch with torchrun --standalone and the configured GPU count.")
    rank = int(os.environ["RANK"])
    local_rank = rank % gpu_count
    torch.cuda.set_device(local_rank)

    initialized_here = False
    if not dist.is_initialized():
        dist.init_process_group(backend="nccl", timeout=datetime.timedelta(hours=3))
        initialized_here = True
    try:
        if dist.get_world_size() != args.context_parallel_size:
            raise SystemExit("torchrun process count must match --context-parallel-size.")
        init_context_parallel(
            context_parallel_size=args.context_parallel_size,
            global_rank=dist.get_rank(), world_size=dist.get_world_size(),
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
        distill_lora = checkpoint_dir / "lora" / "cfg_step_lora.safetensors"
        use_distilled = distill_lora.is_file() and not request.get("negative_prompt", "").strip()
        if use_distilled:
            pipe.dit.load_lora(str(distill_lora), "cfg_step_lora")
            pipe.dit.enable_loras(["cfg_step_lora"])
            frames = pipe.generate_t2v(
                prompt=prompt.strip(), height=height, width=width,
                num_frames=num_frames, num_inference_steps=16,
                use_distill=True, guidance_scale=1.0, generator=generator,
            )[0]
            pipe.dit.disable_all_loras()
        else:
            frames = pipe.generate_t2v(
                prompt=prompt.strip(), negative_prompt=negative_prompt,
                height=height, width=width, num_frames=num_frames,
                num_inference_steps=50, guidance_scale=4.0, generator=generator,
            )[0]
        if rank == 0:
            video = torch.from_numpy(np.asarray(frames))
            video = (video * 255).clamp(0, 255).to(torch.uint8).cpu()
            write_video(
                str(output_file), video, fps=15, video_codec="libx264",
                options={"crf": "18"},
            )
            if not output_file.is_file() or output_file.stat().st_size == 0:
                raise RuntimeError("LongCat did not produce a non-empty MP4.")
            print(f"VIDEO_OUTPUT={output_file}", flush=True)
        dist.barrier()
    finally:
        if initialized_here and dist.is_initialized():
            dist.destroy_process_group()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
