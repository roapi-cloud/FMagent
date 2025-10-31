# FM Agent Interface and Orchestration Design

This document describes the programmable interfaces, orchestration flow, and extension points that power the FM Agent evolutionary system. It consolidates the latest implementation work—including high-level experiment helpers, mutation and evaluation strategies, multi-provider LLM integrations, and manifest persistence—into an English reference for developers.

## 1. Design Goals

- Define a stable, extensible set of agent, orchestrator, and store abstractions that allow heterogeneous backends (local Python, Ray, MCP) to collaborate.
- Support evolutionary workflows: cold start → mutation → evaluation → selection → multi-round evolution.
- Capture profiling, lineage, and manifest data for observability and reproducibility.
- Offer both low-level building blocks and a high-level façade (`ExperimentConfig`, `run_evolution_experiment`) so users can choose between full control and rapid experimentation.

## 2. System Overview

```
+--------------------------------------------------------------+
|                         FmOrchestrator                       |
| (round control / selection / mutation / evaluation / metrics)|
+----------------------+----------------------+----------------+
       | Local Agents   | Ray-Backed Agents    | MCP Agents
       | (in-process)   | (distributed actors) | (remote RPC)
       v                v                      v
   +--------+       +---------+            +-----------+
   |Agent A |       |Agent B  |            |Agent C    |
   +--------+       +---------+            +-----------+
        \             /    \                    /
         \           /      \                  /
          +-------------- Candidate Store -------------+
          | score history / lineage / embeddings / logs|
          +--------------------------------------------+
```

Complementing the orchestrator, the high-level helper builds the full stack—agent configuration, evaluator preset, mutation recipe, manifest path—and returns an `ExperimentResult` containing top candidates and profiling data.

## 3. Core Data Structures

### 3.1 `Candidate`

```python
@dataclass(slots=True)
class Candidate:
    id: str
    content: str
    metadata: dict[str, Any]
    score: float | None = None
    scores: dict[str, float] = field(default_factory=dict)
    parent_id: str | None = None
    lineage: list[str] = field(default_factory=list)
    artifacts: dict[str, str] = field(default_factory=dict)
    embedding: list[float] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
```

### 3.2 `AgentTaskSpec`

```python
@dataclass(slots=True)
class AgentTaskSpec:
    task_id: str
    objective: str
    context: dict[str, Any]
    max_steps: int = 10
    parameters: dict[str, Any] = field(default_factory=dict)
```

### 3.3 `AgentRunResult`

```python
@dataclass(slots=True)
class AgentRunResult:
    task_id: str
    candidates: list[Candidate]
    success: bool
    error: str | None = None
    stats: dict[str, Any] = field(default_factory=dict)
```

### 3.4 `GenericAgent` Protocol

```python
@runtime_checkable
class GenericAgent(Protocol):
    name: str

    async def warmup(self) -> None: ...
    async def run(self, task: AgentTaskSpec) -> AgentRunResult: ...
    async def run_batch(self, tasks: list[AgentTaskSpec]) -> list[AgentRunResult]: ...
    async def shutdown(self) -> None: ...

    def supports_batch(self) -> bool: ...
```

This shared contract allows the orchestrator to invoke agents, regardless of whether they are in-process Python objects, Ray actors, or MCP services.

## 4. Execution Backends

| Backend | Characteristics | Benefits | Trade-offs |
| --- | --- | --- | --- |
| Local | In-process Python class | Lowest latency, simplest integration, ideal for prototyping | Limited isolation and scaling |
| Ray | Distributed actor/task | Horizontal scale, resource tagging, fault isolation | Requires Ray runtime, serialization overhead |
| MCP | Out-of-process service (HTTP/WebSocket/stdio) | Cross-language, strong isolation, central governance | Higher latency, service discovery and auth required |

Each backend implements the `GenericAgent` contract. Existing agents (e.g., `SimpleLocalAgent`, Litellm-based generators) are Local backends; future work can wrap the same interface over Ray or MCP transports.

## 5. Orchestrator Responsibilities

`FmOrchestrator` coordinates evolution by:

1. **Initialization** – warms up all agents.
2. **Cold Start** – generates initial candidates using predefined variants.
3. **Mutation** – applies a `MutationStrategy` (DEAP-based) to parent candidates each round.
4. **Evaluation** – scores new candidates via a composite evaluator (keyword heuristics, mock judge, LLM-based reviewer).
5. **Selection** – retains top or diverse candidates using pluggable `SelectionStrategy` implementations.
6. **Persistence** – stores evaluated candidates and writes a manifest capturing profiling metrics and best candidates.

Key hooks:

```python
await orchestrator.initialize()
await orchestrator.cold_start(base_spec, variants)
await orchestrator.evolve_round(round_id)
await orchestrator.shutdown()
```

Execution is asynchronous; retries apply exponential backoff and record failure counts per agent. Profiling metadata includes cold-start latency, per-round timing, and total evaluations.

## 6. Evaluation Strategies

- **LengthKeywordEvaluator** – fast heuristic scoring for structural completeness.
- **MockLLMJudgeEvaluator** – deterministic pseudo-LLM judge for tests.
- **Litellm-based Evaluators** – real LLM scoring (OpenAI, Anthropic, Gemini, Deepseek) with pydantic validation of JSON responses and offline fallbacks.
- **CompositeEvaluator** – aggregates multiple evaluators and produces a unified primary score plus metric breakdown.

## 7. Mutation and Diversity

- `DeapMutationEngine` wraps DEAP to mutate objectives and context snippets using phrase recipes (e.g., `quality_default`, `risk_focus`).
- Diversity is encouraged via embeddings (character n-gram) and selection strategies like `TopKSelection` or `DiversityAwareTopKSelection`.

## 8. Candidate Storage & Manifest

`InMemoryCandidateStore` (with optional JSONL persistence) maintains candidates, enabling queries:

- `topk(k)` – highest scoring candidates.
- `by_parent(parent_id)` – lineage traversal.
- `filter(predicate)` – custom selection.

After shutdown, the orchestrator writes a manifest containing:

```json
{
  "start_time": 1710000000.0,
  "end_time": 1710000456.0,
  "cold_start_latency": 12.3,
  "rounds": [...],
  "total_evaluations": 21,
  "best_candidate_id": "...",
  "best_score": 0.78,
  "best_candidate_content": "..."
}
```

This aids reproducibility and post-run inspection.

## 9. High-Level Experiment API

To streamline experimentation, the package exposes a convenience layer:

```python
from fm_agent.highlevel import ExperimentConfig, run_evolution_experiment

config = ExperimentConfig(
    objective="Design a continuous improvement plan",
    rounds=2,
    cold_start_variants=("Focus on test coverage", "Focus on observability"),
    defaults={"mutation_recipe": "risk_focus", "selection_k": 3},
)

result = run_evolution_experiment(config)
print(result.best_candidate.score, result.best_candidate.content[:500])
```

Features:

- Automatic provider detection using environment variables (`OPENAI_API_KEY`, `DEEPSEEK_API_KEY`, etc.).
- Configurable presets for evaluators (`default`, `fast`, `lightweight`, `llm-only`).
- Mutation recipes and selection parameters adjustable via config or defaults override.
- Manifest path auto-resolved; store available on the returned `ExperimentResult`.
- Async variant `async_run_evolution_experiment` for integration into existing event loops.

## 10. Lifecycle & Error Handling

| Phase | Action | Notes |
| --- | --- | --- |
| Warmup | `agent.warmup()` | Preload model/context, validate credentials |
| Cold Start | `orchestrator.cold_start()` | Populate initial candidate pool |
| Evolution | `orchestrator.evolve_round()` | Mutation + evaluation + persistence |
| Shutdown | `agent.shutdown()` | Release resources, write manifest |

Error & retry policies:

- `asyncio.wait_for` enforces per-task timeouts.
- Retries use exponential backoff; repeated failures are logged in profiling data.
- Dry-run mode provides deterministic output when LLM keys are unavailable.

## 11. Monitoring Signals

| Metric | Description |
| --- | --- |
| Generation latency | Time to produce candidates per task |
| Success rate | Successful runs vs. attempts |
| Token usage | Prompt/completion consumption from LLM providers |
| Score trajectory | Average/best score per round |
| Diversity index | Pairwise embedding distance, if embeddings enabled |
| Failure reasons | Timeout, HTTP error, validation failure, etc. |

The manifest and profiling dictionary expose these metrics for downstream dashboards.

## 12. Extension Roadmap

1. **Parallel dispatch** – execute multiple mutations concurrently to reduce round latency.
2. **Refinement pass** – apply a second-stage agent to the best candidate for polishing.
3. **Caching layer** – memoize identical prompts/temperatures to save tokens.
4. **Config-driven orchestrator** – load experiment settings from YAML/JSON.
5. **Service backends** – wrap agents with Ray or MCP proxies for scale/isolation.
6. **Visualization** – add CLI/GUI dashboards to inspect evolution in real time.

## 13. Minimal End-to-End Example

```python
from fm_agent.highlevel import ExperimentConfig, run_evolution_experiment

cfg = ExperimentConfig(
    objective="Create a QA improvement roadmap",
    rounds=1,
    cold_start_variants=(
        "Emphasize test automation",
        "Emphasize observability",
        "Emphasize risk mitigation",
    ),
    scoring_preset="default",
)

result = run_evolution_experiment(cfg)
best = result.best_candidate
print(f"Best score: {best.score:.3f}")
print(best.content[:400])
```

This sample mirrors `examples/highlevel_quick_start.py`, demonstrating how little code is required to run an evolutionary loop with real LLM providers when API keys are present.

## 14. Conclusion

The FM Agent architecture offers a layered approach:

- **Core primitives** allow deep customization over agents, evaluators, strategies, and persistence.
- **High-level APIs** accelerate common use cases while remaining extensible via config overrides.
- **Backends** (local, Ray, MCP) can co-exist, enabling gradual scaling from single-machine experiments to service-oriented deployments.

Continued work will focus on parallel execution, refinement strategies, and richer observability while preserving the composable interfaces established here.
