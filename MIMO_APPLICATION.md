# SwarmKit — MiMo 100T Grant Application

**Project:** SwarmKit
**Submission:** https://100t.xiaomimimo.com
**Requested Access:** Plan MAX

---

## The Problem: Multi-Agent Frameworks Are Bloated Distributed Systems

Every multi-agent framework today makes the same architectural mistake: they model agent collaboration as tightly-coupled object graphs. AutoGen wires agents together through nested chat loops with implicit state machines buried in callback chains. CrewAI wraps the same coupling in a friendlier API but ships with a dependency tree that would make a Kubernetes operator blush. Both frameworks conflate *orchestration* with *communication*, forcing developers to reason about framework internals just to wire two agents together.

I've spent years building distributed systems. The lesson is always the same: when you want components to collaborate, you give them a message bus — not a shared-memory apartment. AutoGen and CrewAI are the shared-memory apartments of the multi-agent world. SwarmKit is the message bus.

## Design Philosophy: Four Principles, One Bus

SwarmKit is built on four principles drawn directly from distributed systems practice:

1. **Async pub-sub bus.** Agents communicate exclusively through a central event bus. No agent holds a reference to another. No agent knows how many peers exist. You can add or remove agents at runtime without touching a single line of existing agent code. This is the same decoupling that makes Kafka and NATS work — applied to LLM orchestration.

2. **Stateless agents.** An agent is a system prompt, an LLM config, and a function that takes a message and returns a message. No internal state. No memory. No tool registries. State lives on the bus or in external storage. This makes every agent trivially testable and composable.

3. **YAML-driven configuration.** A complete multi-agent swarm is defined in a single YAML file: agent definitions, routing rules, termination conditions. No Python boilerplate. No subclassing. The YAML *is* the system specification — readable by humans and parseable by machines.

4. **Under 1,000 lines of code.** The entire runtime — bus, agent, swarm orchestrator, LLM client — fits in four files totaling under 1,000 LOC. This is not a goal; it's a constraint. Every line must justify its existence.

## Architecture

```
swarmkit/
├── bus.py      # Async pub-sub message bus (asyncio.Queue-based)
├── agent.py    # Stateless agent: prompt + LLM config + message handler
├── swarm.py    # Orchestrator: reads YAML, wires agents, runs rounds
└── llm.py      # Thin LLM client wrapper (OpenAI-compatible API)
```

**bus.py** implements a topic-based publish-subscribe system. Messages are immutable dicts carrying a `source`, `target`, `content`, and `round` timestamp. Agents subscribe to their own topic and publish to the bus. The bus handles fan-out and ordering.

**agent.py** defines a single `Agent` class. An agent receives a message, prepends it to its system prompt, calls the LLM, and publishes the response. That's it. No branching logic. No tool invocation. The agent's intelligence comes entirely from its prompt and the LLM's reasoning capability.

**swarm.py** reads the YAML config, instantiates agents, connects them to the bus, and runs the orchestration loop. Rounds proceed until a termination condition is met — typically a sentinel string like `FINAL:` in an agent's output. The orchestrator is a simple state machine: *fan-out → collect → check termination → repeat or halt*.

**llm.py** is a thin async wrapper around any OpenAI-compatible API. It handles retries, rate limiting, and token counting. Nothing more.

## Why Xiaomi MiMo

SwarmKit's architecture pushes complexity out of the framework and into the model. Because agents are stateless and communication is simple, the quality of inter-agent reasoning depends entirely on the LLM's ability to interpret context, follow instructions, and produce structured output across turns.

Xiaomi MiMo is a reasoning-optimized model built for exactly this workload. Its chain-of-thought capabilities handle the kind of multi-step, context-dependent reasoning that SwarmKit agents require — interpreting a planner's decomposition, synthesizing research into coherent prose, and emitting structured termination signals. At its price point per call, running a three-agent swarm for multiple rounds remains economically viable for real applications, not just demos. The combination of strong reasoning and low per-token cost is what makes small, fast swarms practical at scale.

Plan MAX access would let us stress-test SwarmKit swarms with deeper reasoning chains, longer contexts, and more complex multi-agent topologies — the exact scenarios where a reasoning model's advantages compound.

## Proof Material: Baseline Run

SwarmKit is not a paper architecture. Here is output from a live baseline run using a planner → researcher → writer swarm:

```
== SwarmKit baseline run ==
Agents: planner → researcher → writer
Round 1: 3 inter-agent messages passed
Termination: writer emitted FINAL: in round 1, swarm terminated cleanly
Runtime: 55.4s

Final answer excerpt:
Imagine you're asking a smart chatbot a question. Sometimes, it might give a
plausible-sounding but incorrect answer... Retrieval-Augmented Generation, or
RAG, is a clever fix for that. Think of it like a super-powered librarian...
```

Three messages. One round. Clean termination. The planner decomposed the task, the researcher gathered context, and the writer produced a coherent explanation — all coordinated through the bus with zero framework-side orchestration logic beyond the YAML config. The model's reasoning strength meant the swarm converged in a single round rather than needing iterative refinement.

## Comparison to AutoGen and CrewAI

| Dimension | SwarmKit | AutoGen | CrewAI |
|---|---|---|---|
| **Lines of code** | ~800 | ~30,000+ | ~15,000+ |
| **Dependencies** | 2 (openai, pyyaml) | 15+ | 20+ |
| **Configuration** | Single YAML file | Python code | Python code + YAML |
| **Agent coupling** | Fully decoupled (bus) | Object references | Object references |
| **Runtime model** | Async rounds | Nested chat loops | Sequential chains |
| **Add new agent** | Add YAML block | Subclass + wire | Subclass + wire |

SwarmKit is roughly 50× smaller than AutoGen and 20× smaller than CrewAI. It has no transitive dependency hell — `openai` for the API client, `pyyaml` for config parsing, and Python's built-in `asyncio` for concurrency. There are no framework-specific base classes to inherit, no hidden state machines to debug, and no magic decorators to memorize.

The tradeoff is intentional: SwarmKit does not try to be a general-purpose agent framework. It does not manage tool execution, code interpretation, or human-in-the-loop workflows (yet). It does one thing — coordinate stateless LLM agents through a message bus — and it does it in under a thousand lines.

## Future Work

With MiMo Plan MAX access, SwarmKit's next milestones are:

- **Tool execution.** Agents will be able to emit structured tool calls that the bus routes to dedicated tool-executor agents. This keeps tool logic out of the agent class and preserves statelessness.
- **Streaming responses.** Token-level streaming from agent to bus, enabling real-time UIs and reducing perceived latency in multi-round swarms.
- **Multi-model swarms.** Different agents backed by different models — a cheap fast model for routing, a deep reasoning model for synthesis. The bus-agnostic architecture makes this a config change, not a code change.
- **Persistent memory.** External memory stores accessible via the bus, allowing agents to accumulate context across swarm runs without violating the stateless-agent principle.

Each of these extends SwarmKit's distributed-systems philosophy: push intelligence to the edges (models), keep the bus simple, and let YAML define the topology.

## Conclusion

SwarmKit proves that multi-agent orchestration does not require a framework with thousands of lines of code and dozens of dependencies. A message bus, stateless agents, and a YAML config are sufficient — when the underlying model can reason well enough to make the simple architecture work. Xiaomi MiMo is that model. Plan MAX access would let us demonstrate that the simplest possible swarm architecture, paired with a strong reasoning model, outperforms bloated frameworks on real tasks.
