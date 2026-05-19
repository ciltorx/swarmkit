"""Smoke test for the async pub-sub bus."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from swarmkit.bus import Bus, Message  # noqa: E402


def test_pub_sub_roundtrip() -> None:
    async def _go() -> list[Message]:
        bus = Bus()
        q = bus.subscribe("swarm")
        await bus.publish(Message(topic="swarm", sender="a", content="hi"))
        await bus.publish(Message(topic="swarm", sender="b", content="bye"))
        out = [await asyncio.wait_for(q.get(), timeout=1.0) for _ in range(2)]
        return out

    msgs = asyncio.run(_go())
    assert [m.sender for m in msgs] == ["a", "b"]
    assert [m.content for m in msgs] == ["hi", "bye"]


def test_wildcard_and_history() -> None:
    async def _go() -> tuple[Message, list[Message]]:
        bus = Bus()
        q = bus.subscribe("*")
        await bus.publish(Message(topic="x", sender="s", content="1"))
        await bus.publish(Message(topic="y", sender="s", content="2"))
        first = await asyncio.wait_for(q.get(), timeout=1.0)
        return first, bus.history()

    first, hist = asyncio.run(_go())
    assert first.topic == "x"
    assert len(hist) == 2
    assert hist[1].topic == "y"


if __name__ == "__main__":
    test_pub_sub_roundtrip()
    test_wildcard_and_history()
    print("bus smoke ok")
