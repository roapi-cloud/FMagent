"""Live Deepseek generation test (optional).

This test will perform a real call if DEEPSEEK_API_KEY is present.
It is marked as slow and will be skipped automatically if the key is missing.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.llm_agent import DeepseekLitellmGeneratingAgent
from fm_agent.models import AgentTaskSpec

DEEPSEEK_KEY = os.getenv("DEEPSEEK_API_KEY")

pytestmark = pytest.mark.asyncio

@pytest.mark.skipif(not DEEPSEEK_KEY, reason="DEEPSEEK_API_KEY not set; skipping live call")
async def test_deepseek_live_generation_basic():
    agent = DeepseekLitellmGeneratingAgent(model="deepseek-chat", temperatures=(0.2, 0.8), dry_run=False)
    spec = AgentTaskSpec(task_id="live_ds1", objective="解释一个高性能数据导入架构", context={}, parameters={})
    result = await agent.run(spec)
    assert result.success
    assert len(result.candidates) == 2
    for c in result.candidates:
        assert c.content.strip() != ""
        # Basic sanity: result should not look like dry-run placeholder
        assert "dry-run variant" not in c.content
        assert c.metadata["dry_run"] is False

@pytest.mark.skipif(not DEEPSEEK_KEY, reason="DEEPSEEK_API_KEY not set; skipping live call")
@pytest.mark.network
async def test_deepseek_live_generation_temperatures_vary():
    agent = DeepseekLitellmGeneratingAgent(model="deepseek-chat", temperatures=(0.1, 0.9), dry_run=False)
    spec = AgentTaskSpec(task_id="live_ds2", objective="给一个实时风控系统的核心模块设计建议", context={}, parameters={})
    result = await agent.run(spec)
    assert result.success
    temps = [c.metadata["temperature"] for c in result.candidates]
    assert temps == [0.1, 0.9]
    contents = [c.content for c in result.candidates]
    # Expect some diversity when temperature differs significantly
    assert contents[0] != contents[1]
