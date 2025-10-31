# FM-Agent Prototype

A lightweight evolutionary orchestration framework for iteratively improving generated artifacts (plans, code sketches, design documents, incident playbooks, quality improvement roadmaps, etc.) using pluggable agents, evaluators, and selection/mutation strategies. This forked prototype is inspired by and adapts concepts from [baidubce/FM-Agent](https://github.com/baidubce/FM-Agent); huge thanks to the original authors for open-sourcing their research and design insights.

## Features
- Async orchestrator with timeout + retry and exponential backoff.
- Pluggable strategies: selection (Top-K, diversity-aware), DEAP-based mutation.
- Multi-metric evaluation (length/keyword heuristic + mock LLM judge) with composite scoring.
- JSONL persistent store (restartable) plus in-memory store.
- Simple local agent & mock agents for testing.
- Lightweight character n-gram embedding + diversity scoring.
- High-level `ExperimentConfig` facade for rapid LLM agent benchmarking, prompt engineering experiments, and AI planning research.
- Built-in support for OpenAI, Anthropic, Gemini, and Deepseek models via `litellm`, plus offline dry-run mode for reproducible tests.
## Real LLM Evaluation (Optional)
Per-model evaluators built on `litellm` backend:
- `OpenAILitellmEvaluator`
- `AnthropicLitellmEvaluator`
- `GeminiLitellmEvaluator`
Plus ensemble: `MultiModelLitellmEvaluator` to average metrics across models.

Set any provider key (examples):
```bash
export OPENAI_API_KEY=sk-...
export ANTHROPIC_API_KEY=anthropic-...
export GOOGLE_API_KEY=AIza...
```

Python usage:
```python
from fm_agent import (
  OpenAILitellmEvaluator,
  AnthropicLitellmEvaluator,
  MultiModelLitellmEvaluator,
  CompositeEvaluator,
  LengthKeywordEvaluator,
)

ensemble = MultiModelLitellmEvaluator([
  OpenAILitellmEvaluator(model="gpt-4o-mini"),
  AnthropicLitellmEvaluator(model="claude-3-haiku-20240307"),
])
evaluator = CompositeEvaluator([
  LengthKeywordEvaluator(keywords=["plan", "risk"]),
  ensemble,
])
```

Offline fallback: if keys missing or `dry_run=True`, each evaluator returns deterministic heuristic scores.
## Quick Start
```bash
pip install -r requirements.txt
python -m fm_agent.cli --rounds 2 --print-best --verbose
```

## Real LLM Generation (Agents)
Per-provider generation agents (using litellm backend):
- `OpenAILlmGeneratingAgent`
- `AnthropicLlmGeneratingAgent`
- `GeminiLlmGeneratingAgent`
 - `DeepseekLitellmGeneratingAgent`

### Provider Auto-Detection
If only `DEEPSEEK_API_KEY` is set the examples and `main.py` will use Deepseek models (default `deepseek-chat`).
If `OPENAI_API_KEY` is present (and Deepseek absent) OpenAI will be used. You can force a provider by setting the desired API key and leaving the other unset.
Evaluation layer mirrors this with `DeepseekLitellmEvaluator` / `OpenAILitellmEvaluator`.

### Deepseek Generation
Add your `DEEPSEEK_API_KEY` to a `.env` file (see `.env.example`). Then:

```python
import asyncio, dotenv
from fm_agent import DeepseekLitellmGeneratingAgent, AgentTaskSpec

dotenv.load_dotenv()

agent = DeepseekLitellmGeneratingAgent(model="deepseek-chat", temperatures=(0.2,0.6,1.0))
spec = AgentTaskSpec(task_id="ds1", objective="Generate an improved data pipeline plan", context={}, parameters={})

async def run():
  result = await agent.run(spec)
  for c in result.candidates:
    print(c.metadata["temperature"], c.content[:100])

asyncio.run(run())
```

Example usage:
```python
from fm_agent import (
  OpenAILlmGeneratingAgent,
  FmOrchestrator,
  InMemoryCandidateStore,
  TopKSelection,
  DeapMutationEngine,
  CompositeEvaluator,
  LengthKeywordEvaluator,
  OpenAILitellmEvaluator,
  AgentTaskSpec,
)

agent = OpenAILlmGeneratingAgent(model="gpt-4o-mini", temperature=0.3, dry_run=False)
store = InMemoryCandidateStore()
selection = TopKSelection(k=1)
mutation = DeapMutationEngine(["Refine", "Add metrics", "Clarify risks"], generations=1, population_size=4)
evaluator = CompositeEvaluator([
  LengthKeywordEvaluator(keywords=["plan", "risk"]),
  OpenAILitellmEvaluator(model="gpt-4o-mini", dry_run=True),  # scoring; dry-run if key missing
])
orch = FmOrchestrator(
  [agent], store, evaluator=evaluator, selection_strategy=selection, mutation_strategy=mutation
)

import asyncio
async def run():
  await orch.initialize()
  base = AgentTaskSpec(task_id="gen", objective="Draft improvement plan", context={}, parameters={})
  await orch.cold_start(base, [{"objective": "Initial high-level plan"}])
  await orch.evolve_round(1)
  best = store.topk(1)
  print(best[0].content)
  await orch.shutdown()

asyncio.run(run())
```

## YAML Config Example
```yaml
objective: "Draft a roadmap for scaling the system"
selection:
  type: diversity_topk
  k: 3
  score_weight: 0.6
  diversity_weight: 0.4
evaluator:
  length_keyword:
    keywords: ["plan", "roadmap"]
    length_weight: 0.4
  mock_llm_judge: true
mutation:
  phrases: ["Add KPIs", "Refine timeline", "Clarify risks", "Add metrics"]
rounds: 3
parent_pool_size: 2
```
Run with:
```bash
python -m fm_agent.cli --config config.yaml --print-best
```

## Architecture Overview
- `FmOrchestrator`: coordinates agent executions, applies selection and mutation each round.
- `SelectionStrategy`: chooses parents (TopK, DiversityAwareTopK). Easy to extend.
- `MutationStrategy`: produces new `AgentTaskSpec` objects (currently DEAP bitstring engine).
- `Evaluator`: returns `EvaluatorResult` with primary score + metrics dict.
- `JsonlCandidateStore`: append-only JSONL persistence; can reload on restart.
- `embedding.py`: n-gram vector + simple diversity scoring used by diversity selection.

## Technical Report Alignment
For deeper background on the system design, see
[`docs/FMAgent_TechReport(1).pdf`](docs/FMAgent_TechReport(1).pdf). The report walks through the
evolutionary loop, evaluation stack, and observability model that this repository implements, and it
remains the canonical reference for architectural decisions.

## Extending
1. Implement a new evaluator: subclass `Evaluator` or supply an object with `evaluate(candidate)` returning `EvaluatorResult`.
2. Add a mutation strategy: implement `mutate(parents, round_id) -> list[AgentTaskSpec]`.
3. Create a richer agent: follow `GenericAgent` protocol (async `run`).
4. Plug into CLI: expose via config fields or custom wrapper.

## Testing
```bash
pytest -q
```
Key tests:
- `test_store_jsonl.py`: persistence round-trip.
- `test_retry_orchestrator.py`: retry logic success after synthetic failure.
- `test_fm_agent.py`: core functions & DEAP mutation.

## Future Work
- Real LLM judge integration (OpenAI / Anthropic / Gemini).
- Advanced diversity metrics (semantic embeddings).
- Parallel / distributed execution (Ray backend).
- Metrics & tracing (Prometheus / OpenTelemetry).
- Multi-objective optimization & Pareto fronts.

## License
Licensed under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0).
