from pathlib import Path


class LongCatEngine:
    """Explicit integration boundary for the upstream LongCat-Video runtime.

    This class intentionally does not import or imitate upstream internals.
    A real adapter will be implemented only after the pinned upstream code,
    checkpoints, and a compatible GPU environment have been installed and tested.
    """

    def __init__(self, source_dir: Path, checkpoint_dir: Path) -> None:
        self.source_dir = source_dir
        self.checkpoint_dir = checkpoint_dir

    def readiness(self) -> dict[str, object]:
        source_present = self.source_dir.is_dir()
        checkpoints_present = self.checkpoint_dir.is_dir() and any(
            self.checkpoint_dir.iterdir()
        )
        return {
            "source_present": source_present,
            "checkpoints_present": checkpoints_present,
            "generation_ready": False,
            "reason": (
                "Inference adapter is not implemented or GPU-validated."
                if source_present and checkpoints_present
                else "Upstream source and/or model checkpoints are missing."
            ),
        }

    def generate(self, prompt: str, output_dir: Path) -> Path:
        raise NotImplementedError(
            "LongCat inference is not connected yet. Do not report a job as generated."
        )
