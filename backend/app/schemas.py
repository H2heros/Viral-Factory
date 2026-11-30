from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, HttpUrl


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobCreate(BaseModel):
    prompt: str = Field(min_length=8, max_length=4000)
    negative_prompt: str = Field(default="", max_length=1500)
    voiceover_text: str = Field(default="", max_length=1000)
    duration_seconds: int = Field(default=9, ge=3, le=9)
    aspect_ratio: str = Field(default="9:16", pattern=r"^(9:16|16:9|1:1)$")
    resolution: str = Field(default="480p", pattern=r"^480p$")
    model_config = {"extra": "forbid"}


class JobView(BaseModel):
    id: str
    status: JobStatus
    prompt: str
    negative_prompt: str = ""
    voiceover_text: str = ""
    duration_seconds: int
    aspect_ratio: str
    resolution: str
    created_at: datetime
    updated_at: datetime
    error: str | None = None
    artifact_url: str | None = None


class WorkerClaim(BaseModel):
    worker_id: str = Field(min_length=3, max_length=128, pattern=r"^[a-zA-Z0-9._-]+$")


class WorkerLease(BaseModel):
    worker_id: str = Field(min_length=3, max_length=128, pattern=r"^[a-zA-Z0-9._-]+$")
    lease_token: str = Field(min_length=32, max_length=64)


class WorkerFinish(WorkerLease):
    artifact_url: HttpUrl


class WorkerFail(WorkerLease):
    error: str = Field(min_length=1, max_length=1000)


class HealthView(BaseModel):
    status: str
    service: str
    generation_ready: bool
    note: str


class IdeaRequest(BaseModel):
    idea: str = Field(min_length=8, max_length=4000)
    duration_seconds: int = Field(default=6, ge=3, le=9)
    aspect_ratio: str = Field(default="9:16", pattern=r"^(9:16|16:9|1:1)$")


class StoryboardScene(BaseModel):
    timecode: str = Field(min_length=1, max_length=40)
    visual: str = Field(min_length=1, max_length=500)
    action: str = Field(min_length=1, max_length=500)
    camera: str = Field(min_length=1, max_length=300)


class CreativePlan(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    enhanced_prompt: str = Field(min_length=8, max_length=4000)
    negative_prompt: str = Field(default="", max_length=1500)
    narration_text: str = Field(default="", max_length=1000)
    visual_style: str = Field(min_length=1, max_length=200)
    lighting: str = Field(min_length=1, max_length=200)
    storyboard: list[StoryboardScene] = Field(min_length=2, max_length=6)
