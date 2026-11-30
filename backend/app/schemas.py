from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobCreate(BaseModel):
    prompt: str = Field(min_length=8, max_length=4000)
    duration_seconds: int = Field(default=9, ge=3, le=9)
    aspect_ratio: str = Field(default="9:16", pattern=r"^(9:16|16:9|1:1)$")
    resolution: str = Field(default="480p", pattern=r"^(480p|720p)$")

    model_config = {"extra": "forbid"}


class JobView(BaseModel):
    id: str
    status: JobStatus
    prompt: str
    duration_seconds: int
    aspect_ratio: str
    resolution: str
    created_at: datetime
    updated_at: datetime
    error: str | None = None


class HealthView(BaseModel):
    status: str
    service: str
    generation_ready: bool
    note: str
