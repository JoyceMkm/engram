from __future__ import annotations

import json
from typing import Any

import httpx

from engram_core.config import Settings, settings


class LLMClient:
    """Minimal, dependency-light OpenAI-compatible async client (no heavy framework wrappers)."""

    def __init__(self, cfg: Settings = settings) -> None:
        self.cfg = cfg

    @property
    def is_configured(self) -> bool:
        return self.cfg.llm_configured

    async def chat_completion(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        response_json: bool = False,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        if not self.is_configured:
            raise RuntimeError("ENGRAM_LLM_API_KEY is not configured in .env")

        url = f"{self.cfg.engram_llm_base_url.rstrip('/')}/chat/completions"
        payload: dict[str, Any] = {
            "model": model or self.cfg.engram_chat_model,
            "messages": messages,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if response_json:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.cfg.engram_llm_api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()

    async def structured_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> dict[str, Any]:
        data = await self.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model=model or self.cfg.engram_extract_model,
            response_json=True,
            temperature=0.1,
        )
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)
