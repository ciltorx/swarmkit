"""Agent: a persona + a small toolbox + a MiMo brain wired to the bus."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .bus import Bus, Message
from .llm import MiMoClient


# A tool is any callable taking a string input and returning a string output.
Tool = Callable[[str], str]


@dataclass
class Agent:
    name: str
    system_prompt: str
    llm: MiMoClient
    tools: dict[str, Tool] = field(default_factory=dict)
    model: str | None = None
    max_tokens: int = 2000
    temperature: float = 0.7

    def _format_tools(self) -> str:
        if not self.tools:
            return ""
        listing = "\n".join(f"- {name}" for name in self.tools)
        return (
            "\n\nAvailable tools (invoke by emitting a single line "
            "`TOOL: <name> <arg>` anywhere in your reply):\n" + listing
        )

    def _maybe_run_tools(self, text: str) -> str:
        if not self.tools or "TOOL:" not in text:
            return ""
        out_lines: list[str] = []
        for raw in text.splitlines():
            line = raw.strip()
            if not line.startswith("TOOL:"):
                continue
            rest = line[len("TOOL:"):].strip()
            name, _, arg = rest.partition(" ")
            tool = self.tools.get(name)
            if not tool:
                out_lines.append(f"[tool:{name}] not found")
                continue
            try:
                result = tool(arg.strip())
            except Exception as exc:  # surface tool errors to the swarm
                result = f"error: {exc!r}"
            out_lines.append(f"[tool:{name}] {result}")
        return "\n".join(out_lines)

    def _build_prompt(self, task: str, transcript: list[Message]) -> list[dict[str, str]]:
        sys = self.system_prompt + self._format_tools()
        convo: list[dict[str, str]] = [{"role": "system", "content": sys}]
        # Inject the task as the user turn.
        convo.append({"role": "user", "content": f"TASK: {task}"})
        # Replay the transcript as alternating turns, attributing each line.
        if transcript:
            lines = [f"[{m.sender}] {m.content}" for m in transcript]
            convo.append(
                {
                    "role": "user",
                    "content": "Conversation so far:\n" + "\n\n".join(lines)
                    + f"\n\nYou are {self.name}. Respond per your role. "
                    "Be concise. If the task is solved, prefix your reply with "
                    "`FINAL:` and give the final answer.",
                }
            )
        else:
            convo.append(
                {
                    "role": "user",
                    "content": f"You are {self.name}. Open the collaboration "
                    "with your contribution. Be concise.",
                }
            )
        return convo

    async def step(self, bus: Bus, task: str, round_no: int) -> Message:
        transcript = [m for m in bus.history() if m.topic == "swarm"]
        prompt = self._build_prompt(task, transcript)
        content = await self.llm.chat(
            prompt,
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        tool_output = self._maybe_run_tools(content)
        if tool_output:
            content = content + "\n\n" + tool_output
        msg = Message(
            topic="swarm",
            sender=self.name,
            content=content or "(no content)",
            meta={"round": round_no, "kind": "agent"},
        )
        await bus.publish(msg)
        return msg

    # --- default toolbox -------------------------------------------------
    @staticmethod
    def default_tools() -> dict[str, Tool]:
        def wc(arg: str) -> str:
            return f"words={len(arg.split())} chars={len(arg)}"

        def echo(arg: str) -> str:
            return arg

        return {"wordcount": wc, "echo": echo}
