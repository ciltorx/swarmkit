# SwarmKit

A minimal multi-agent orchestration framework. Define agents in YAML, give the
swarm a task, and let them collaborate over a typed async message bus until one
of them emits a `FINAL:` answer. Core under 1000 lines, no heavy dependencies,
local-first. Agents powered by Xiaomi MiMo.

If you have outgrown a single prompt and CrewAI / AutoGen feel like a rewrite of
your stack, SwarmKit is the smaller building block in between.

## Why

- **One mental model.** Agents are processes, the bus is a topic, the swarm
  is a scheduler. That is the whole framework.
- **Readable internals.** Three files do the real work: `bus.py`, `agent.py`,
  `swarm.py`. Open them in one screen.
- **Local-first.** Targets an OpenAI-compatible MiMo endpoint by default;
  swap the base URL to point at anything that speaks `/v1/chat/completions`.
- **No magic.** No dynamic class loading, no global registry, no decorator
  stack to debug. Round-robin scheduling with a string-based termination
  signal. Replace it when you outgrow it.

## Architecture

```
                 ┌──────────────────────────────────────────┐
                 │                Swarm                     │
                 │  round-robin scheduler · max_rounds N    │
                 │  termination on `FINAL:` in agent reply  │
                 └─────────────────┬────────────────────────┘
                                   │ schedules
              ┌────────────┬───────┼────────┬─────────────┐
              ▼            ▼       ▼        ▼             ▼
        ┌─────────┐  ┌─────────┐  ...  ┌─────────┐
        │ Agent A │  │ Agent B │       │ Agent N │
        │ persona │  │ persona │       │ persona │
        │ tools   │  │ tools   │       │ tools   │
        └────┬────┘  └────┬────┘       └────┬────┘
             │ publish    │ publish         │ publish
             ▼            ▼                 ▼
        ┌─────────────────────────────────────────┐
        │        Bus  (async pub-sub)             │
        │  topics · bounded queues · history log  │
        └─────────────────────────────────────────┘
                          │
                          ▼
                  ┌───────────────┐
                  │  MiMoClient   │  POST /v1/chat/completions
                  │  xmtp/mimo-*  │  (Xiaomi MiMo, OpenAI-shape)
                  └───────────────┘
```

The `Bus` is a single in-process broker. Each subscriber owns a bounded
`asyncio.Queue`; on overflow the oldest message is dropped to keep producers
non-blocking. The transcript is replayed into every agent on every turn, so
agents are stateless between calls — the bus is the only shared state.

## Quickstart

```bash
pip install -r requirements.txt

# point at your MiMo endpoint (defaults shown)
export MIMO_BASE_URL=http://localhost:20128/v1
export MIMO_API_KEY=bagol
export MIMO_MODEL=xmtp/mimo-v2.5

python scripts/run_baseline.py
# or via the CLI
python -m swarmkit.cli run --agents examples/agents.yaml --task-file examples/sample_task.txt
```

## Defining a swarm

`examples/agents.yaml`:

```yaml
max_rounds: 6
terminator: "FINAL:"
agents:
  - name: planner
    model: xmtp/mimo-v2.5-pro
    system_prompt: |
      You are PLANNER. Decompose the task into 3-5 steps. Hand off.
  - name: writer
    model: xmtp/mimo-v2.5-pro
    tools: [wordcount]
    system_prompt: |
      Produce the final prose. Prefix with `FINAL:` when done.
```

Programmatic use is symmetric:

```python
import asyncio
from swarmkit import Swarm

swarm = Swarm.from_yaml("examples/agents.yaml")
final, history = asyncio.run(swarm.run("Write a 200-word explainer on RAG."))
print(final)
```

## Tools

Tools are plain callables (`str -> str`) registered on an `Agent`. Agents
invoke them by emitting a line `TOOL: <name> <arg>`; the runtime executes
the call and appends `[tool:name] result` to the agent's reply before
publishing to the bus. The default toolbox ships `wordcount` and `echo`;
add your own by extending `Agent.default_tools` or constructing `Agent`
directly.

## Termination

A run ends when any agent emits the configured terminator (`FINAL:` by
default) or after `max_rounds` full passes. The safety net guarantees
forward progress even if the model never signals completion — the last
turn becomes the answer.

## Layout

```
src/swarmkit/   bus.py · agent.py · swarm.py · llm.py · cli.py
examples/       agents.yaml · sample_task.txt
scripts/        run_baseline.py
tests/          test_bus.py · test_llm.py
```

## Status

Pre-1.0. Single-process only; no persistence; no streaming. Designed as a
substrate for experimentation, not a production runtime. Issues and PRs
welcome.

## License

MIT.
