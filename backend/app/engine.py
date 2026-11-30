"""Readiness checks for the pinned upstream LongCat inference adapter."""
import os
from pathlib import Path


class LongCatEngine:
    def __init__(self, source_dir: Path, checkpoint_dir: Path) -> None:
        self.source_dir = source_dir
        self.checkpoint_dir = checkpoint_dir

    def readiness(self) -> dict[str, object]:
        source_present = (self.source_dir / "longcat_video").is_dir()
        required = ("tokenizer", "text_encoder", "vae", "scheduler", "dit")
        missing = [name for name in required if not (self.checkpoint_dir / name).is_dir()]
        adapter_present = Path(__file__).resolve().parents[1].joinpath(
            "worker", "longcat_inference.py"
        ).is_file()
        cuda_visible = bool(os.getenv("CUDA_VISIBLE_DEVICES") not in {"", "-1"})
        ready = source_present and not missing and adapter_present and cuda_visible
        return {
            "source_present": source_present,
            "checkpoints_present": not missing,
            "missing_checkpoint_components": missing,
            "adapter_present": adapter_present,
            "cuda_visibility_configured": cuda_visible,
            "generation_ready": False,
            "reason": (
                "Static prerequisites appear present; a real CUDA inference smoke test is still required."
                if ready else "LongCat source, checkpoint components, adapter, or CUDA visibility is missing."
            ),
        }
