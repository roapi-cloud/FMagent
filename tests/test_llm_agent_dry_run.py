"""Dry-run tests for LLM generating agents."""
from __future__ import annotations

from fm_agent import (
    OpenAILitellmGeneratingAgent,
    AnthropicLitellmGeneratingAgent,
    GeminiLitellmGeneratingAgent,
    AgentTaskSpec,
)

import pytest

@pytest.mark.asyncio
async def test_openai_llm_agent_dry_run():
    agent = OpenAILitellmGeneratingAgent(dry_run=True, temperatures=(0.1, 0.5, 0.9))
    spec = AgentTaskSpec(task_id="t1", objective="Improve build pipeline", context={}, parameters={})
    result = await agent.run(spec)
    assert result.success
    assert len(result.candidates) == 3
    temps = {c.metadata["temperature"] for c in result.candidates}
    assert temps == {0.1, 0.5, 0.9}
    for c in result.candidates:
        assert c.metadata["dry_run"] is True
        assert "dry-run variant" in c.content

@pytest.mark.asyncio
async def test_anthropic_llm_agent_dry_run():
    agent = AnthropicLitellmGeneratingAgent(dry_run=True)
    spec = AgentTaskSpec(task_id="t2", objective="Refactor architecture", context={}, parameters={})
    result = await agent.run(spec)
    assert result.success
    assert result.candidates[0].metadata["dry_run"] is True

@pytest.mark.asyncio
async def test_gemini_llm_agent_dry_run():
    agent = GeminiLitellmGeneratingAgent(dry_run=True)
    spec = AgentTaskSpec(task_id="t3", objective="Enhance observability", context={}, parameters={})
    result = await agent.run(spec)
    assert result.success
    assert "dry-run variant" in result.candidates[0].content
