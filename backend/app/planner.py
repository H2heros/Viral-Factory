"""Optional local creative director powered by a user-hosted Ollama instance."""
from __future__ import annotations

import json
import os

import httpx

from .schemas import CreativePlan, IdeaRequest


class PlannerUnavailable(Exception):
    pass


SYSTEM_PROMPT = """You are the creative director of Viral Factory, a short-form video studio.
Turn the user's idea into a practical, visually coherent text-to-video plan.
Keep the original intent. Do not invent dialogue, brands, celebrities, or copyrighted characters.
Write in the same language as the user, except that enhanced_prompt must be a detailed visual prompt in English for the video model.
Return JSON only with these exact fields:
title, enhanced_prompt, negative_prompt, narration_text, visual_style, lighting, storyboard.
storyboard must contain 2 to 6 scenes. Each scene has timecode, visual, action, camera.
Keep each scene concise and ensure the total sequence fits the requested duration.
Avoid text overlays, subtitles, logos, and impossible camera cuts. Describe concrete visible actions. Provide one concise spoken narration in the user's language in narration_text; leave it empty if voice would weaken the idea.
"""


async def plan_video(request: IdeaRequest) -> CreativePlan:
    base_url = os.getenv("VIRAL_FACTORY_PLANNER_URL", "http://127.0.0.1:11434").rstrip("/")
    model = os.getenv("VIRAL_FACTORY_PLANNER_MODEL", "qwen2.5:7b")
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"User idea: {request.idea}\n"
                    f"Duration: {request.duration_seconds} seconds\n"
                    f"Aspect ratio: {request.aspect_ratio}\n"
                    "Create the production-ready plan."
                ),
            },
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=5.0)) as client:
            response = await client.post(f"{base_url}/api/chat", json=payload)
            response.raise_for_status()
        content = response.json()["message"]["content"]
        parsed = json.loads(content)
        return CreativePlan.model_validate(parsed)
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
        raise PlannerUnavailable(
            "Local creative AI unavailable. Start Ollama and download the configured model."
        ) from exc
