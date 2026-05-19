"""Thin client for the MiMo (OpenAI-compatible) chat completions endpoint."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx


DEFAULT_BASE_URL = os.environ.get("MIMO_BASE_URL", "http://localhost:20128/v1")
DEFAULT_API_KEY = os.environ.get("MIMO_API_KEY", "bagol")
DEFAULT_MODEL = os.environ.get("MIMO_MODEL", "xmtp/mimo-v2.5")


@dataclass
class MiMoClient:
    """OpenAI-compatible chat client targeting Xiaomi MiMo.

    Streaming is intentionally avoided — the server occasionally ships an
    SSE-prefixed response even for non-stream requests, so we tolerate both
    and parse defensively.
    """

    base_url: str = DEFAULT_BASE_URL
    api_key: str = DEFAULT_API_KEY
    model: str = DEFAULT_MODEL
    timeout: float = 120.0

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _extract_content(payload: Any) -> str:
        try:
            choice = payload["choices"][0]
            msg = choice.get("message") or choice.get("delta") or {}
            return (msg.get("content") or "").strip()
        except (KeyError, IndexError, TypeError):
            return ""

    @staticmethod
    def _parse_body(body: str) -> dict[str, Any]:
        body = body.strip()
        if not body:
            return {}
        # The server sometimes wraps non-stream responses with `data: ` prefix.
        if body.startswith("data:"):
            for line in body.splitlines():
                line = line.strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload and payload != "[DONE]":
                    import json
                    return json.loads(payload)
            return {}
        import json
        return json.loads(body)

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **extra: Any,
    ) -> str:
        body = {
            "model": model or self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
            **extra,
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=body,
            )
            resp.raise_for_status()
            payload = self._parse_body(resp.text)

        content = self._extract_content(payload)
        if not content:
            # One retry with a larger budget — MiMo can spend the entire
            # budget on reasoning_tokens and emit empty visible content.
            body["max_tokens"] = max(3000, max_tokens + 1000)
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=body,
                )
                resp.raise_for_status()
                payload = self._parse_body(resp.text)
            content = self._extract_content(payload)
        return content

    def chat_sync(self, messages: list[dict[str, str]], **kw: Any) -> str:
        import asyncio
        return asyncio.run(self.chat(messages, **kw))
