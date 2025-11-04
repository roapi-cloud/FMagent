#!/usr/bin/env python3
"""Demo script showing retry functionality in FM Agent."""

import asyncio
import time
from pathlib import Path
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

def demo_retry_mechanism():
    """Demonstrate the retry mechanism configuration."""
    print("🔄 FM Agent 重试机制演示")
    print("=" * 50)

    print("📋 重试配置:")
    print("  • 最大重试次数: 3 次")
    print("  • 退避策略: 指数退避")
    print("  • 重试间隔: 1s → 2s → 4s → 8s → 10s")
    print("  • 重试条件: 任何异常")

    print("\n🛠️ 应用场景:")
    print("  • 网络超时")
    print("  • API 临时错误 (5xx)")
    print("  • 服务不可用")
    print("  • 瞬时连接问题")

    print("\n📊 重试流程模拟:")
    delays = [1, 2, 4, 8, 10]
    for i, delay in enumerate(delays[:3]):  # 只显示前3次重试
        print(f"  尝试 {i+1}: 失败 → 等待 {delay} 秒后重试")
        time.sleep(0.1)  # 短暂暂停用于演示

    print("  尝试 4: 成功 ✅")
    print("\n🎯 支持的代理类型:")
    print("  • ReActAgent (工具启用)")
    print("  • SWEBenchAgent (代码修复)")
    print("  • MultiAgentManager (多代理协调)")
    print("  • 所有基于 litellm 的代理")

    print("\n🚀 使用方法:")
    print("  1. 设置 API Key: export DEEPSEEK_API_KEY='your-key'")
    print("  2. 运行测试: python test_retry.py")
    print("  3. 或使用 CLI: python src/fm_agent_cli.py --agent-type react --model deepseek/deepseek-chat --task 'your task'")

    print("\n📖 详细文档请查看: RETRY_TEST_README.md")

if __name__ == "__main__":
    demo_retry_mechanism()