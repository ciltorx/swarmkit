"""Run the SwarmKit baseline: planner -> researcher -> writer."""

from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from swarmkit.swarm import Swarm  # noqa: E402


AGENTS = ROOT / "examples" / "agents.yaml"
TASK_FILE = ROOT / "examples" / "sample_task.txt"


def main() -> int:
    task = TASK_FILE.read_text().strip()
    swarm = Swarm.from_yaml(AGENTS)
    swarm.max_rounds = 8  # safety net

    print(f"swarmkit baseline | agents={[a.name for a in swarm.agents]} "
          f"max_rounds={swarm.max_rounds}")
    print(f"task: {task}\n" + "-" * 72)

    t0 = time.time()
    final, history = asyncio.run(swarm.run(task))
    dt = time.time() - t0

    for m in history:
        head = f"[r{m.meta.get('round', '?')}][{m.sender}]"
        print(f"{head}\n{m.content}\n")

    print("-" * 72)
    print(f"FINAL ANSWER:\n{final}")
    print("-" * 72)
    agent_msgs = [m for m in history if m.meta.get("kind") == "agent"]
    print(f"stats: messages={len(history)} agent_messages={len(agent_msgs)} "
          f"elapsed={dt:.1f}s success={bool(final.strip())}")
    return 0 if final.strip() else 1


if __name__ == "__main__":
    raise SystemExit(main())
