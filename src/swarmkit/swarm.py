"""Swarm orchestrator: round-robin scheduling with FINAL: termination."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import yaml

from .agent import Agent
from .bus import Bus, Message
from .llm import MiMoClient


@dataclass
class Swarm:
    agents: list[Agent]
    bus: Bus = field(default_factory=Bus)
    max_rounds: int = 8
    terminator: str = "FINAL:"

    @classmethod
    def from_yaml(cls, path: str | Path, *, llm: MiMoClient | None = None) -> "Swarm":
        data = yaml.safe_load(Path(path).read_text())
        llm = llm or MiMoClient()
        default_tools = Agent.default_tools()
        agents: list[Agent] = []
        for spec in data.get("agents", []):
            tool_names = spec.get("tools") or []
            tools = {n: default_tools[n] for n in tool_names if n in default_tools}
            agents.append(
                Agent(
                    name=spec["name"],
                    system_prompt=spec["system_prompt"].strip(),
                    llm=llm,
                    tools=tools,
                    model=spec.get("model"),
                    max_tokens=spec.get("max_tokens", 2000),
                    temperature=spec.get("temperature", 0.7),
                )
            )
        return cls(
            agents=agents,
            max_rounds=data.get("max_rounds", 8),
            terminator=data.get("terminator", "FINAL:"),
        )

    def _is_final(self, msg: Message) -> bool:
        return self.terminator in msg.content

    def extract_final(self, msg: Message) -> str:
        idx = msg.content.find(self.terminator)
        if idx < 0:
            return msg.content.strip()
        return msg.content[idx + len(self.terminator):].strip()

    async def run(self, task: str) -> tuple[str, list[Message]]:
        """Run round-robin until an agent emits ``FINAL:`` or rounds expire."""
        await self.bus.publish(
            Message(topic="swarm", sender="orchestrator", content=task,
                    meta={"round": 0, "kind": "task"})
        )
        final_answer = ""
        last_msg: Message | None = None
        for r in range(1, self.max_rounds + 1):
            for agent in self.agents:
                msg = await agent.step(self.bus, task, r)
                last_msg = msg
                if self._is_final(msg):
                    final_answer = self.extract_final(msg)
                    return final_answer, self.bus.history()
        # Safety net: no FINAL emitted — synthesize an answer from the last turn.
        final_answer = (last_msg.content if last_msg else "").strip()
        return final_answer, self.bus.history()
