from __future__ import annotations

import json
from typing import Any

import httpx

from core.config import Settings


class LLMService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def enabled(self) -> bool:
        return bool(self._settings.openai_api_key)

    async def complete_text(self, prompt: str, timeout_seconds: int) -> str:
        if not self.enabled:
            raise RuntimeError("LLM not configured")

        payload: dict[str, Any] = {
            "model": self._settings.openai_model,
            "input": prompt,
        }

        headers = {
            "Authorization": f"Bearer {self._settings.openai_api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.post(
                "https://api.openai.com/v1/responses",
                headers=headers,
                content=json.dumps(payload),
            )
            response.raise_for_status()
            data = response.json()

        # Expected shape from Responses API.
        output = data.get("output", [])
        if not output:
            return ""

        texts: list[str] = []
        for item in output:
            for content_item in item.get("content", []):
                if content_item.get("type") == "output_text":
                    texts.append(content_item.get("text", ""))

        return "\n".join(texts).strip()