"""Async pub-sub message bus.

Topology: a single in-process broker with topic-based fan-out. Subscribers
receive messages via ``asyncio.Queue`` so backpressure is bounded and
consumers can run independently. The bus is intentionally simple — no
persistence, no acks, no retries. If you need those, layer them on top.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import AsyncIterator
from uuid import uuid4


@dataclass
class Message:
    """A single event on the bus.

    ``topic`` routes the message; ``sender`` is informational; ``content``
    is the payload (free-form string for LLM exchange). ``meta`` carries
    structured side-channel data (round number, kind, etc.).
    """

    topic: str
    sender: str
    content: str
    meta: dict = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid4().hex[:8])
    ts: float = field(default_factory=time.time)

    def short(self, n: int = 160) -> str:
        c = self.content.replace("\n", " ").strip()
        return c if len(c) <= n else c[: n - 1] + "…"


class Bus:
    """In-process async pub-sub.

    Each subscription gets its own bounded queue. ``publish`` is non-blocking
    for the producer; if a queue is full the oldest item is dropped to keep
    the swarm moving. Use ``stream`` for a long-lived consumer or ``history``
    for a replayable transcript.
    """

    def __init__(self, queue_size: int = 256) -> None:
        self._queue_size = queue_size
        self._subs: dict[str, list[asyncio.Queue[Message]]] = {}
        self._history: list[Message] = []
        self._lock = asyncio.Lock()

    async def publish(self, msg: Message) -> None:
        async with self._lock:
            self._history.append(msg)
            queues = list(self._subs.get(msg.topic, ())) + list(self._subs.get("*", ()))
        for q in queues:
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            await q.put(msg)

    def subscribe(self, topic: str = "*") -> asyncio.Queue[Message]:
        q: asyncio.Queue[Message] = asyncio.Queue(maxsize=self._queue_size)
        self._subs.setdefault(topic, []).append(q)
        return q

    async def stream(self, topic: str = "*") -> AsyncIterator[Message]:
        q = self.subscribe(topic)
        while True:
            yield await q.get()

    def history(self, topic: str | None = None) -> list[Message]:
        if topic is None:
            return list(self._history)
        return [m for m in self._history if m.topic == topic]

    def clear(self) -> None:
        self._history.clear()
