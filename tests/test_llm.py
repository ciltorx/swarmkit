"""MiMo connectivity smoke test.

Skips gracefully if the endpoint is unreachable so the suite can run
in CI without the local LLM.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import httpx  # noqa: E402

from swarmkit.llm import MiMoClient  # noqa: E402


def test_mimo_ping() -> None:
    client = MiMoClient()

    async def _go() -> str:
        try:
            return await client.chat(
                [{"role": "user", "content": "Reply with only the word PONG."}],
                max_tokens=2000,
                temperature=0.0,
            )
        except (httpx.ConnectError, httpx.ReadError):
            return "__SKIP__"

    out = asyncio.run(_go())
    if out == "__SKIP__":
        print("mimo unreachable — skipping")
        return
    assert out, "empty content from MiMo"
    assert "PONG" in out.upper(), f"unexpected reply: {out!r}"


if __name__ == "__main__":
    test_mimo_ping()
    print("mimo smoke ok")
