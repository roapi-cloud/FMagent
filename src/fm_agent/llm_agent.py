"""LLM generating agents using litellm backend.

Provides base class for single or multi-variant candidate generation with
dry-run fallback (no network). Each variant can use different temperature.
"""
from __future__ import annotations

import uuid
import time
from dataclasses import dataclass
from typing import List, Sequence
import re
import json
import os
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .tools import ToolExecutor, ToolCallParser, tools_registry
from .interfaces import GenericAgent, ExecutionError
from .models import AgentRunResult, AgentTaskSpec, Candidate
from .utils.config import ModelConfig

try:  # pragma: no cover - optional dependency
    import litellm
except Exception:  # pragma: no cover
    litellm = None  # type: ignore

try:  # pragma: no cover - optional dependency
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore

SYSTEM_PROMPT = "You are an autonomous planning assistant. Improve or expand the user's artifact concisely."


def _sanitize(text: str) -> str:
    return text.strip()


# Retry decorator for LLM calls
_llm_retry = retry(
    stop=stop_after_attempt(3),  # Retry up to 3 times
    wait=wait_exponential(multiplier=1, min=1, max=10),  # Exponential backoff: 1, 2, 4, 8, 10 seconds
    retry=retry_if_exception_type(Exception),  # Retry on any exception
    reraise=True  # Re-raise the last exception if all retries fail
)


@dataclass(slots=True)
class LitellmBaseGeneratingAgent(GenericAgent):
    name: str
    model: str
    temperatures: Sequence[float] = (0.2,)
    max_tokens: int = 512
    dry_run: bool = False

    async def warmup(self) -> None:  # noqa: D401
        return

    async def shutdown(self) -> None:  # noqa: D401
        return

    def supports_batch(self) -> bool:
        return False

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        start = time.perf_counter()
        variants: List[Candidate] = []
        for idx, temp in enumerate(self.temperatures):
            try:
                content = self._generate_content(task, temperature=temp, variant_index=idx)
            except Exception as exc:  # pragma: no cover - defensive
                return AgentRunResult(task_id=task.task_id, candidates=[], success=False, error=str(exc))
            cand = Candidate(
                id=uuid.uuid4().hex,
                content=content,
                metadata={
                    "agent": self.name,
                    "model": self.model,
                    "temperature": temp,
                    "objective": task.objective,
                    "dry_run": self.dry_run or (litellm is None),
                },
                parent_id=task.context.get("parent_id"),
                lineage=list(task.context.get("lineage", [])),
            )
            cand.lineage.append(cand.id)
            variants.append(cand)
        elapsed = time.perf_counter() - start
        return AgentRunResult(
            task_id=task.task_id,
            candidates=variants,
            success=True,
            stats={"generated": len(variants), "latency_sec": elapsed},
        )

    def _build_prompt(self, task: AgentTaskSpec, temperature: float, variant_index: int) -> list[dict]:
        user_content = (
            f"Objective: {task.objective}\nContext: {json.dumps(task.context, ensure_ascii=False)}\n"
            "Generate an improved version."
        )
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    def _generate_content(self, task: AgentTaskSpec, *, temperature: float, variant_index: int) -> str:
        if self.dry_run or litellm is None:
            return _sanitize(
                f"[dry-run variant {variant_index} temp={temperature}] Objective: {task.objective}\nContext keys: {list(task.context.keys())}"
            )

    def _generate_content(self, task: AgentTaskSpec, *, temperature: float, variant_index: int) -> str:
        if self.dry_run or litellm is None:
            return _sanitize(
                f"[dry-run variant {variant_index} temp={temperature}] Objective: {task.objective}\nContext keys: {list(task.context.keys())}"
            )

        # Special handling for ModelScope models - use direct OpenAI client
        if hasattr(self, '_model_provider') and self._model_provider:
            # Check if this is a ModelScope provider by base_url
            base_url = getattr(self._model_provider, 'base_url', '')
            if base_url and 'modelscope' in base_url.lower():
                return self._generate_with_openai_client(task, temperature, variant_index)

        messages = self._build_prompt(task, temperature, variant_index)
        params = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.max_tokens,
        }
        # Deepseek special handling: provide api_key & provider hint if model matches
        if self.model.startswith("deepseek"):
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if api_key:
                params["api_key"] = api_key
                # Some litellm versions require custom provider hint
                if hasattr(litellm, "completion"):
                    params["custom_llm_provider"] = "deepseek"
        
        # Call litellm with retry
        completion = _llm_retry(litellm.completion)(**params)
        choice = completion.get("choices", [{}])[0]
        msg = choice.get("message", {})
        content = msg.get("content", "") or choice.get("text", "")
        if not content:
            raise ExecutionError("Empty content from LLM")
        return _sanitize(content)

    def _generate_with_openai_client(self, task: AgentTaskSpec, temperature: float, variant_index: int) -> str:
        """Generate content using direct OpenAI client for ModelScope and similar providers."""
        if OpenAI is None:
            raise ExecutionError("OpenAI client not available. Install with: pip install openai")

        # Get provider configuration from instance attribute
        provider = getattr(self, '_model_provider', None)
        if not provider:
            raise ExecutionError("ModelScope provider configuration not found")

        # Create OpenAI client with custom base URL
        client = OpenAI(
            base_url=provider.base_url,
            api_key=provider.api_key,
        )

        messages = self._build_prompt(task, temperature, variant_index)

        # Make the API call
        response = client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=self.max_tokens,
            stream=False  # We'll handle streaming later if needed
        )

        content = response.choices[0].message.content
        if not content:
            raise ExecutionError("Empty content from ModelScope API")

        return _sanitize(content)


class OpenAILitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    def __init__(self, name: str = "openai-gen", model: str = "gpt-4o-mini", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name=name, model=model, temperatures=temperatures, dry_run=dry_run)


class AnthropicLitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    def __init__(self, name: str = "anthropic-gen", model: str = "claude-3-haiku-20240307", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name=name, model=model, temperatures=temperatures, dry_run=dry_run)


class GeminiLitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    def __init__(self, name: str = "gemini-gen", model: str = "gemini-1.5-flash", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name=name, model=model, temperatures=temperatures, dry_run=dry_run)


class DeepseekLitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    """Generation agent for Deepseek via litellm.

    Use models like "deepseek-chat" or "deepseek-coder". Requires DEEPSEEK_API_KEY in environment.
    """

    def __init__(self, name: str = "deepseek-gen", model: str = "deepseek-chat", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name=name, model=model, temperatures=temperatures, dry_run=dry_run)


@dataclass(slots=True)
class MultiBackendAgent(GenericAgent):
    """Agent that can use multiple backends/models for hybrid task completion."""

    name: str
    models: List[ModelConfig]
    selection_strategy: str = "round_robin"
    temperatures: Sequence[float] = (0.2,)
    max_tokens: int = 512
    dry_run: bool = False

    def __post_init__(self):
        self._model_index = 0
        self._usage_count = {model.model: 0 for model in self.models}

    async def warmup(self) -> None:
        return

    async def shutdown(self) -> None:
        return

    def supports_batch(self) -> bool:
        return False

    def _select_model(self, task: AgentTaskSpec) -> ModelConfig:
        """Select which model to use based on the strategy."""
        if self.selection_strategy == "primary":
            return self.models[0]
        elif self.selection_strategy == "round_robin":
            model = self.models[self._model_index % len(self.models)]
            self._model_index += 1
            return model
        elif self.selection_strategy == "load_balance":
            # Select the least used model
            least_used = min(self._usage_count.items(), key=lambda x: x[1])
            model = next(m for m in self.models if m.model == least_used[0])
            self._usage_count[model.model] += 1
            return model
        elif self.selection_strategy == "task_based":
            # Simple task-based selection
            task_content = task.objective.lower()
            if any(keyword in task_content for keyword in ["code", "programming", "debug", "fix"]):
                # Prefer coding models for coding tasks
                coding_models = [m for m in self.models if "coder" in m.model.lower() or "code" in m.model.lower()]
                if coding_models:
                    return coding_models[0]
            elif any(keyword in task_content for keyword in ["analyze", "review", "understand"]):
                # Prefer reasoning models for analysis tasks
                reasoning_models = [m for m in self.models if "gpt-4" in m.model.lower() or "claude" in m.model.lower()]
                if reasoning_models:
                    return reasoning_models[0]
            # Default to first model
            return self.models[0]
        else:
            return self.models[0]

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        start = time.perf_counter()

        # Select model based on strategy
        selected_model = self._select_model(task)

        # Set up the model provider for litellm
        provider = selected_model.model_provider

        # Create a temporary single-model agent for this task
        temp_agent = LitellmBaseGeneratingAgent(
            name=f"{self.name}-{selected_model.model}",
            model=selected_model.model,
            temperatures=self.temperatures,
            max_tokens=self.max_tokens,
            dry_run=self.dry_run
        )

        # Pass provider information for special handling
        temp_agent._model_provider = provider

        # Special handling for ModelScope - don't set environment variables
        if 'modelscope' not in provider.provider.lower():
            if provider.base_url:
                os.environ[f"{provider.provider.upper()}_BASE_URL"] = provider.base_url
            if provider.api_key:
                os.environ[f"{provider.provider.upper()}_API_KEY"] = provider.api_key

        # Run the task with the selected model
        result = await temp_agent.run(task)

        # Update metadata to include which model was used
        for candidate in result.candidates:
            candidate.metadata["selected_model"] = selected_model.model
            candidate.metadata["model_provider"] = provider.provider
            candidate.metadata["selection_strategy"] = self.selection_strategy

        elapsed = time.perf_counter() - start
        result.stats["selection_time"] = elapsed - (result.stats.get("latency_sec", 0))

        return result


@dataclass(slots=True)
class MultiAgentManager(GenericAgent):
    """Multi-agent manager that coordinates different specialized agents for complex tasks."""

    name: str
    model: str
    temperatures: Sequence[float] = (0.2,)
    max_tokens: int = 4096
    dry_run: bool = False
    agent_type: str = "supervisor"  # "supervisor" or "mam"

    def __post_init__(self):
        # Import prompts here to avoid circular imports
        from .prompt import (
            ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT,
            ISSUE_RESOLVE_PROBLEM_DECODER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_MAM_SYSTEM_PROMPT,
        )

        self.prompts = {
            "supervisor": ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT,
            "problem_decoder": ISSUE_RESOLVE_PROBLEM_DECODER_SYSTEM_PROMPT,
            "solution_mapper": ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT,
            "problem_solver": ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT,
            "reviewer": ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT,
            "mam": ISSUE_RESOLVE_MAM_SYSTEM_PROMPT,
        }

        self.conversation_history = []
        self.current_agent = None
        self.max_attempts = 3

    async def warmup(self) -> None:
        return

    async def shutdown(self) -> None:
        return

    def supports_batch(self) -> bool:
        return False

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        start = time.perf_counter()

        try:
            if self.agent_type == "supervisor":
                result = await self._run_supervisor_workflow(task)
            elif self.agent_type == "mam":
                result = await self._run_mam_workflow(task)
            else:
                raise ExecutionError(f"Unknown agent type: {self.agent_type}")

            elapsed = time.perf_counter() - start
            result.stats["total_time"] = elapsed
            return result

        except Exception as exc:
            elapsed = time.perf_counter() - start
            return AgentRunResult(
                task_id=task.task_id,
                candidates=[],
                success=False,
                error=str(exc),
                stats={"total_time": elapsed}
            )

    async def _run_supervisor_workflow(self, task: AgentTaskSpec) -> AgentRunResult:
        """Run the supervisor workflow coordinating problem_decoder, solution_mapper, problem_solver."""
        self.conversation_history = []
        attempts = 0

        while attempts < self.max_attempts:
            try:
                # Supervisor decides next agent
                supervisor_response = await self._call_agent(
                    "supervisor",
                    task,
                    f"Attempt {attempts + 1}: {task.objective}"
                )

                next_agent = self._extract_next_agent(supervisor_response)

                if next_agent == "FINISH":
                    # Task completed successfully
                    return AgentRunResult(
                        task_id=task.task_id,
                        candidates=[self._create_candidate(task, supervisor_response)],
                        success=True,
                        stats={"attempts": attempts + 1}
                    )
                elif next_agent == "FIX FAILED":
                    # Task failed after max attempts
                    return AgentRunResult(
                        task_id=task.task_id,
                        candidates=[],
                        success=False,
                        error="Fix failed after maximum attempts",
                        stats={"attempts": attempts + 1}
                    )
                elif next_agent in ["problem_decoder", "solution_mapper", "problem_solver"]:
                    # Call the specified agent
                    agent_response = await self._call_agent(
                        next_agent,
                        task,
                        supervisor_response
                    )

                    # Add to conversation history
                    self.conversation_history.append({
                        "agent": next_agent,
                        "response": agent_response
                    })

                    attempts += 1
                else:
                    raise ExecutionError(f"Unknown next agent: {next_agent}")

            except Exception as exc:
                attempts += 1
                if attempts >= self.max_attempts:
                    raise ExecutionError(f"Supervisor workflow failed after {attempts} attempts: {exc}")

        return AgentRunResult(
            task_id=task.task_id,
            candidates=[],
            success=False,
            error="Maximum attempts exceeded",
            stats={"attempts": attempts}
        )

    async def _run_mam_workflow(self, task: AgentTaskSpec) -> AgentRunResult:
        """Run the MAM workflow coordinating issue_resolver and reviewer."""
        self.conversation_history = []

        # First call issue resolver
        issue_resolver_response = await self._call_agent(
            "mam",
            task,
            "Please start by calling the issue resolver agent."
        )

        # Then call reviewer
        reviewer_response = await self._call_agent(
            "mam",
            task,
            f"Issue resolver completed: {issue_resolver_response}\nPlease call the reviewer agent."
        )

        # Final response
        final_response = await self._call_agent(
            "mam",
            task,
            f"Reviewer completed: {reviewer_response}\nPlease finish the task."
        )

        return AgentRunResult(
            task_id=task.task_id,
            candidates=[self._create_candidate(task, final_response)],
            success=True,
            stats={"mam_workflow": True}
        )

    async def _call_agent(self, agent_role: str, task: AgentTaskSpec, context: str) -> str:
        """Call a specific agent role with appropriate prompt and context."""
        system_prompt = self.prompts[agent_role]

        # Build conversation context
        conversation_context = "\n".join([
            f"{msg['agent']}: {msg['response'][:500]}..."
            for msg in self.conversation_history[-3:]  # Last 3 messages
        ])

        user_content = f"""
Task: {task.objective}
Context: {json.dumps(task.context, ensure_ascii=False)}
Previous conversation:
{conversation_context}

Current instruction: {context}
"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        # Use litellm to call the model
        if self.dry_run or litellm is None:
            return f"[dry-run] {agent_role} response for: {task.objective[:100]}..."

        try:
            # Call litellm with retry
            response = _llm_retry(litellm.completion)(
                model=self.model,
                messages=messages,
                temperature=self.temperatures[0],
                max_tokens=self.max_tokens,
            )
            return response.choices[0].message.content.strip()
        except Exception as exc:
            raise ExecutionError(f"Failed to call {agent_role}: {exc}")

    def _extract_next_agent(self, response: str) -> str:
        """Extract next agent from supervisor response."""
        response_lower = response.lower()

        # Check for finish conditions
        if "finish" in response_lower or "completed" in response_lower:
            return "FINISH"
        if "fix failed" in response_lower or "failed" in response_lower:
            return "FIX FAILED"

        # Extract agent names
        if "problem_decoder" in response_lower:
            return "problem_decoder"
        elif "solution_mapper" in response_lower:
            return "solution_mapper"
        elif "problem_solver" in response_lower:
            return "problem_solver"

        # Default fallback
        return "FINISH"

    def _create_candidate(self, task: AgentTaskSpec, response: str) -> Candidate:
        """Create a candidate from agent response."""
        return Candidate(
            id=uuid.uuid4().hex,
            content=response,
            metadata={
                "agent": self.name,
                "model": self.model,
                "agent_type": self.agent_type,
                "conversation_history": self.conversation_history,
                "objective": task.objective,
            },
            parent_id=task.context.get("parent_id"),
            lineage=list(task.context.get("lineage", [])),
        )


@dataclass(slots=True)
class SWEBenchAgent(MultiAgentManager):
    """SWE-Bench optimized agent with specialized prompts and workflow."""

    name: str
    model: str
    temperatures: Sequence[float] = (0.1,)  # Lower temperature for coding tasks
    max_tokens: int = 8192  # Higher token limit for complex tasks
    dry_run: bool = False

    def __post_init__(self):
        # Use SWE-Bench specific prompts
        from .prompt import (
            SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11,
            ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT,
        )

        self.prompts = {
            "supervisor": ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT,
            "problem_decoder": SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11,
            "solution_mapper": ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT,
            "problem_solver": ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT,
            "reviewer": ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT,
        }

        self.conversation_history = []
        self.current_agent = None
        self.max_attempts = 5  # Allow more attempts for complex issues

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        """Enhanced run method with SWE-Bench specific logic."""
        start = time.perf_counter()

        try:
            # Pre-process task for SWE-Bench format
            processed_task = self._preprocess_swe_task(task)

            # Run the supervisor workflow
            result = await self._run_supervisor_workflow(processed_task)

            # Post-process results
            result = self._postprocess_swe_result(result, processed_task)

            elapsed = time.perf_counter() - start
            result.stats["total_time"] = elapsed
            return result

        except Exception as exc:
            elapsed = time.perf_counter() - start
            return AgentRunResult(
                task_id=task.task_id,
                candidates=[],
                success=False,
                error=str(exc),
                stats={"total_time": elapsed}
            )

    def _preprocess_swe_task(self, task: AgentTaskSpec) -> AgentTaskSpec:
        """Pre-process task for SWE-Bench format."""
        # Extract issue description and repository info
        context = task.context.copy()

        # Add SWE-Bench specific context
        if "issue_description" not in context:
            context["issue_description"] = task.objective

        if "repo_root" not in context:
            context["repo_root"] = "./"

        # Add guiding questions for problem decoder
        context["guiding_questions"] = """
1. What is the specific problem described in the issue?
2. What files are likely affected by this issue?
3. What is the expected behavior after the fix?
4. Are there any test cases that should validate the fix?
"""

        return AgentTaskSpec(
            task_id=task.task_id,
            objective=task.objective,
            context=context,
            max_steps=task.max_steps,
            parameters=task.parameters
        )

    def _postprocess_swe_result(self, result: AgentRunResult, task: AgentTaskSpec) -> AgentRunResult:
        """Post-process results for SWE-Bench evaluation."""
        if result.success and result.candidates:
            # Extract code changes from the final response
            final_candidate = result.candidates[0]

            # Look for code blocks in the response
            import re
            code_blocks = re.findall(r'```.*?\n(.*?)```', final_candidate.content, re.DOTALL)

            # Add extracted code to metadata
            final_candidate.metadata["extracted_code_blocks"] = code_blocks
            final_candidate.metadata["code_block_count"] = len(code_blocks)

            # Check if this looks like a valid fix
            has_code_changes = len(code_blocks) > 0
            final_candidate.metadata["has_code_changes"] = has_code_changes

        return result


@dataclass(slots=True)
class ReActAgent(GenericAgent):
    """ReAct agent that can execute tools based on LLM responses."""

    name: str
    model: str
    temperatures: Sequence[float] = (0.2,)
    max_tokens: int = 4096
    dry_run: bool = False
    max_steps: int = 10

    def __post_init__(self):
        # Initialize tools from registry
        tools = []
        for tool_name, tool_class in tools_registry.items():
            try:
                tools.append(tool_class())
            except Exception as e:
                # Skip tools that can't be initialized
                continue

        self.tool_executor = ToolExecutor(tools)
        self.conversation_history = []

    async def warmup(self) -> None:
        return

    async def shutdown(self) -> None:
        return

    def supports_batch(self) -> bool:
        return False

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        start = time.perf_counter()

        try:
            result = await self._run_react_loop(task)
            elapsed = time.perf_counter() - start
            result.stats["total_time"] = elapsed
            return result

        except Exception as exc:
            elapsed = time.perf_counter() - start
            return AgentRunResult(
                task_id=task.task_id,
                candidates=[],
                success=False,
                error=str(exc),
                stats={"total_time": elapsed}
            )

    async def _run_react_loop(self, task: AgentTaskSpec) -> AgentRunResult:
        """Run the ReAct loop: Think → Act → Observe → Repeat."""
        self.conversation_history = []

        for step in range(self.max_steps):
            # Generate response with tool access
            response = await self._generate_with_tools(task, step)

            # Parse tool calls from response
            tool_calls = ToolCallParser.parse_tool_calls(response)

            if not tool_calls:
                # No more tool calls, return final response
                return AgentRunResult(
                    task_id=task.task_id,
                    candidates=[self._create_candidate(task, response)],
                    success=True,
                    stats={"steps": step + 1, "tool_calls": 0}
                )

            # Execute tools and collect results
            tool_results = []
            for tool_call in tool_calls:
                try:
                    result = await self.tool_executor.execute_tool(tool_call)
                    tool_results.append(f"Tool {tool_call.name} result: {result}")
                except Exception as exc:
                    tool_results.append(f"Tool {tool_call.name} error: {str(exc)}")

            # Add tool results to conversation history
            observation = "\n".join(tool_results)
            self.conversation_history.append({
                "role": "assistant",
                "content": response
            })
            self.conversation_history.append({
                "role": "system",
                "content": f"Tool execution results:\n{observation}"
            })

        # Max steps reached
        final_response = "Maximum steps reached. Task may be incomplete."
        return AgentRunResult(
            task_id=task.task_id,
            candidates=[self._create_candidate(task, final_response)],
            success=False,
            error="Maximum steps exceeded",
            stats={"steps": self.max_steps, "tool_calls": len(tool_calls) if 'tool_calls' in locals() else 0}
        )

    async def _generate_with_tools(self, task: AgentTaskSpec, step: int) -> str:
        """Generate response with access to tools."""
        if self.dry_run or litellm is None:
            return f"[dry-run step {step}] Would generate response with tool access for: {task.objective[:100]}..."

        # Build system prompt with tool descriptions
        system_prompt = self._build_tool_system_prompt()

        # Build conversation messages
        messages = [{"role": "system", "content": system_prompt}]

        # Add conversation history
        messages.extend(self.conversation_history)

        # Add current task
        task_context = f"""
Task: {task.objective}
Context: {json.dumps(task.context, ensure_ascii=False)}
Step: {step + 1}/{self.max_steps}

Please think step by step and use tools if needed to complete this task.
"""

        messages.append({"role": "user", "content": task_context})

        # Generate response
        try:
            # Call litellm with retry
            completion = _llm_retry(litellm.completion)(
                model=self.model,
                messages=messages,
                temperature=self.temperatures[0],
                max_tokens=self.max_tokens,
            )
            response = completion.choices[0].message.content.strip()
            return response
        except Exception as exc:
            raise ExecutionError(f"Failed to generate response: {exc}")

    def _build_tool_system_prompt(self) -> str:
        """Build system prompt that includes available tools."""
        tool_descriptions = []
        for tool_name, tool_class in tools_registry.items():
            try:
                # Get tool description from class docstring or name
                description = getattr(tool_class, '__doc__', f'Tool: {tool_name}')
                if description:
                    description = description.strip().split('\n')[0]  # First line only
                else:
                    description = f'Tool: {tool_name}'

                # Get parameters if available
                if hasattr(tool_class, 'parameters'):
                    params = tool_class.parameters
                    param_desc = []
                    if 'properties' in params:
                        for param_name, param_info in params['properties'].items():
                            param_type = param_info.get('type', 'unknown')
                            param_desc = param_info.get('description', '')
                            param_desc.append(f"  - {param_name} ({param_type}): {param_desc}")
                    if param_desc:
                        description += "\nParameters:\n" + "\n".join(param_desc)

                tool_descriptions.append(f"- {tool_name}: {description}")
            except Exception:
                tool_descriptions.append(f"- {tool_name}: Tool for {tool_name}")

        tools_section = "\n".join(tool_descriptions)

        return f"""You are an autonomous AI assistant that can use tools to help complete tasks.

Available tools:
{tools_section}

To use a tool, respond with a tool call in one of these formats:
1. JSON format: {{"tool": "tool_name", "arguments": {{"param1": "value1", "param2": "value2"}}}}
2. Function call format: tool_name(param1="value1", param2="value2")
3. XML format: <tool_call name="tool_name"><param1>value1</param1><param2>value2</param2></tool_call>

After receiving tool results, continue working on the task. When finished, provide your final answer without tool calls.

Think step by step and use tools strategically to gather information and perform actions."""

    def _create_candidate(self, task: AgentTaskSpec, response: str) -> Candidate:
        """Create a candidate from agent response."""
        return Candidate(
            id=uuid.uuid4().hex,
            content=response,
            metadata={
                "agent": self.name,
                "model": self.model,
                "agent_type": "react",
                "conversation_history": self.conversation_history,
                "objective": task.objective,
                "tool_enabled": True,
            },
            parent_id=task.context.get("parent_id"),
            lineage=list(task.context.get("lineage", [])),
        )


__all__ = [
    "LitellmBaseGeneratingAgent",
    "OpenAILitellmGeneratingAgent",
    "AnthropicLitellmGeneratingAgent",
    "GeminiLitellmGeneratingAgent",
    "DeepseekLitellmGeneratingAgent",
    "MultiBackendAgent",
    "MultiAgentManager",
    "SWEBenchAgent",
    "ReActAgent",
]

