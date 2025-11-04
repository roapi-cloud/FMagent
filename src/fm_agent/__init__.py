"""Core FM Agent package providing agent abstractions, orchestrator, and storage utilities."""

from .models import Candidate, AgentTaskSpec, AgentRunResult
from .interfaces import GenericAgent
from .agents import SimpleLocalAgent
from .llm_agent import (
    LitellmBaseGeneratingAgent,
    OpenAILitellmGeneratingAgent,
    AnthropicLitellmGeneratingAgent,
    GeminiLitellmGeneratingAgent,
    DeepseekLitellmGeneratingAgent,
    MultiBackendAgent,
    MultiAgentManager,
    SWEBenchAgent,
    ReActAgent,
)
from .orchestrator import FmOrchestrator
from .store import InMemoryCandidateStore
from .store_jsonl import JsonlCandidateStore
from .evolution import DeapMutationEngine
from .strategies import (
    SelectionStrategy,
    MutationStrategy,
    TopKSelection,
    RoundRobinSelection,
    DiversityAwareTopKSelection,
)
from .evaluator import (
    Evaluator,
    EvaluatorResult,
    LengthKeywordEvaluator,
    MockLLMJudgeEvaluator,
    CompositeEvaluator,
)
from .embedding import ensure_embedding, char_ngram_embedding
from .llm_evaluator import (
    LitellmBaseEvaluator,
    OpenAILitellmEvaluator,
    AnthropicLitellmEvaluator,
    GeminiLitellmEvaluator,
    MultiModelLitellmEvaluator,
    DeepseekLitellmEvaluator,
)

__all__ = [
    # Models / core
    "AgentRunResult",
    "AgentTaskSpec",
    "Candidate",
    # Agents & orchestrator
    "SimpleLocalAgent",
    "LitellmBaseGeneratingAgent",
    "OpenAILitellmGeneratingAgent",
    "AnthropicLitellmGeneratingAgent",
    "GeminiLitellmGeneratingAgent",
    "DeepseekLitellmGeneratingAgent",
    "MultiBackendAgent",
    "MultiAgentManager",
    "SWEBenchAgent",
    "ReActAgent",
    "FmOrchestrator",
    # Stores
    "InMemoryCandidateStore",
    "JsonlCandidateStore",
    # Strategies
    "SelectionStrategy",
    "MutationStrategy",
    "TopKSelection",
    "RoundRobinSelection",
    "DiversityAwareTopKSelection",
    # Evolution engine
    "DeapMutationEngine",
    # Evaluators
    "Evaluator",
    "EvaluatorResult",
    "LengthKeywordEvaluator",
    "MockLLMJudgeEvaluator",
    "CompositeEvaluator",
    # LLM evaluator (unified)
    "LitellmBaseEvaluator",
    "OpenAILitellmEvaluator",
    "AnthropicLitellmEvaluator",
    "GeminiLitellmEvaluator",
    "MultiModelLitellmEvaluator",
    "DeepseekLitellmEvaluator",
    # Embedding utilities
    "ensure_embedding",
    "char_ngram_embedding",
    # Protocol
    "GenericAgent",
]
