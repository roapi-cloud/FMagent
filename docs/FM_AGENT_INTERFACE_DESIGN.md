# FM Agent 接口与编排设计

本文档描述了为 FM Agent 进化系统提供动力的可编程接口、编排流程和扩展点。它将最新的实现工作——包括高层实验助手、变异和评估策略、多提供商 LLM 集成以及清单持久化——整合到一个英文参考中供开发者使用。

## 1. 设计目标

- 定义一套稳定的、可扩展的代理、编排器和存储抽象，允许异构后端（本地 Python、Ray、MCP）协作。
- 支持进化工作流：冷启动 → 变异 → 评估 → 选择 → 多轮进化。
- 捕获分析、血统和清单数据以实现可观察性和可重现性。
- 提供低层构建块和高层外观（`ExperimentConfig`、`run_evolution_experiment`），让用户可以在完全控制和快速实验之间选择。

## 2. 系统概述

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

补充编排器，高层助手构建完整栈——代理配置、评估器预设、变异配方、清单路径——并返回包含顶级候选者和分析数据的 `ExperimentResult`。

### 2.1 Issue-to-Fix Flow (Multi-Agent Coordination)

为了澄清当用户提交 GitHub Issue 时系统的响应方式，以下 Mermaid 图表跟踪从初始接收到审查和提交的监督驱动流程。这个插图映射到编排器层次结构，并显示人类验证可以干预的地方。

```mermaid
flowchart TD
    A[Start / 用户提交GitHub Issue URL] --> B[input_handler_node\n加载仓库与上下文]
    B --> C[Supervisor Agent\n路线决策]
    C -->|初步分析| D[Problem Decoder\n解析需求与定位Bug]
    D -->|生成问题描述&代码上下文| C
    C -->|制定方案| E[Solution Mapper\n规划改动步骤]
    E -->|详细改动计划| C
    C -->|执行修改| F[Problem Solver\n应用代码改动]
    F -->|修改结果| C
    C -->|需要复查?| G{Human-in-the-loop?}
    G -->|是| C
    G -->|否| H[Supervisor决策下一步]

    H --> I[Multi-Agent Manager\n(仅层级图)]
    I --> J[Issue Resolve Graph\n(上方Supervisor流程)]
    J --> K{修复完成?}
    K -->|否| I
    K -->|是| L[Reviewer Agent\n生成与运行测试]
    L --> M{测试通过?}
    M -->|是| N[Submit Fix / 输出补丁与报告]
    M -->|否| I
```

该图表暴露了两个循环：

- **Supervisor 迭代** – 重复分析、规划和解决，直到自动检查（或人类审查员）满意。
- **审查和测试循环** – 如果测试失败，管理器将控制路由回规划，以便生成新的修复。

此流程与接下来描述的进化编排器配对：监督步骤映射到选择和变异，而审查员对应于评估器和清单阶段。

## 3. 核心数据结构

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

### 3.4 `GenericAgent` 协议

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

此共享契约允许编排器调用代理，无论它们是进程内 Python 对象、Ray 演员还是 MCP 服务。

## 4. 执行后端

| 后端 | 特性 | 优势 | 权衡 |
| --- | --- | --- | --- |
| Local | 进程内 Python 类 | 最低延迟、最简单集成、原型理想 | 隔离和扩展有限 |
| Ray | 分布式演员/任务 | 水平扩展、资源标记、故障隔离 | 需要 Ray 运行时、序列化开销 |
| MCP | 进程外服务 (HTTP/WebSocket/stdio) | 跨语言、强隔离、中央治理 | 更高延迟、服务发现和认证必需 |

每个后端实现 `GenericAgent` 契约。现有的代理（例如 `SimpleLocalAgent`、基于 Litellm 的生成器）是 Local 后端；未来工作可以在 Ray 或 MCP 传输上包装相同接口。

## 5. 编排器职责

`FmOrchestrator` 通过以下方式协调进化：

1. **初始化** – 预热所有代理。
2. **冷启动** – 使用预定义变体生成初始候选者。
3. **变异** – 每轮对父候选者应用 `MutationStrategy`（基于 DEAP）。
4. **评估** – 通过复合评估器（关键词启发式、模拟判断、基于 LLM 的审查员）对新候选者评分。
5. **选择** – 使用可插拔 `SelectionStrategy` 实现保留顶级或多样候选者。
6. **持久化** – 存储评估候选者和写入捕获分析指标和最佳候选者的清单。

关键钩子：

```python
await orchestrator.initialize()
await orchestrator.cold_start(base_spec, variants)
await orchestrator.evolve_round(round_id)
await orchestrator.shutdown()
```

执行是异步的；重试应用指数退避并记录每个代理的失败计数。分析元数据包括冷启动延迟、每轮计时和总评估。

## 6. 评估策略

- **LengthKeywordEvaluator** – 快速启发式评分用于结构完整性。
- **MockLLMJudgeEvaluator** – 确定性伪 LLM 判断用于测试。
- **基于 Litellm 的评估器** – 真实 LLM 评分（OpenAI、Anthropic、Gemini、Deepseek），具有 JSON 响应的 pydantic 验证和离线回退。
- **CompositeEvaluator** – 聚合多个评估器并产生统一的首要分数加上指标细分。

## 7. 变异与多样性

- `DeapMutationEngine` 包装 DEAP 以使用短语配方（例如 `quality_default`、`risk_focus`）变异目标和上下文片段。
- 通过嵌入（字符 n-gram）和选择策略如 `TopKSelection` 或 `DiversityAwareTopKSelection` 鼓励多样性。

## 8. 候选存储与清单

`InMemoryCandidateStore`（带有可选 JSONL 持久化）维护候选者，支持查询：

- `topk(k)` – 最高评分候选者。
- `by_parent(parent_id)` – 血统遍历。
- `filter(predicate)` – 自定义选择。

关闭后，编排器写入包含以下内容的清单：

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

这有助于可重现性和运行后检查。

## 9. 高层实验 API

为了简化实验，包暴露了一个便利层：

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

特性：

- 使用环境变量（`OPENAI_API_KEY`、`DEEPSEEK_API_KEY` 等）自动检测提供商。
- 可配置评估器预设（`default`、`fast`、`lightweight`、`llm-only`）。
- 通过配置或默认覆盖调整变异配方和选择参数。
- 清单路径自动解析；存储在返回的 `ExperimentResult` 上可用。
- 异步变体 `async_run_evolution_experiment` 用于集成到现有事件循环。

## 10. 生命周期与错误处理

| 阶段 | 动作 | 注释 |
| --- | --- | --- |
| Warmup | `agent.warmup()` | 预加载模型/上下文、验证凭据 |
| Cold Start | `orchestrator.cold_start()` | 填充初始候选池 |
| Evolution | `orchestrator.evolve_round()` | 变异 + 评估 + 持久化 |
| Shutdown | `agent.shutdown()` | 释放资源、写入清单 |

错误与重试策略：

- `asyncio.wait_for` 强制每任务超时。
- 重试使用指数退避；重复失败记录在分析数据中。
- 干运行模式在 LLM 密钥不可用时提供确定性输出。

## 11. 监控信号

| 指标 | 描述 |
| --- | --- |
| 生成延迟 | 每任务产生候选的时间 |
| 成功率 | 成功运行 vs. 尝试 |
| Token 使用 | 来自 LLM 提供商的提示/完成消耗 |
| 分数轨迹 | 每轮平均/最佳分数 |
| 多样性指数 | 如果启用嵌入，则为成对嵌入距离 |
| 失败原因 | 超时、HTTP 错误、验证失败等 |

清单和分析字典为下游仪表板暴露这些指标。

## 12. 扩展路线图

1. **并行调度** – 并发执行多个变异以减少轮延迟。
2. **精炼通道** – 对最佳候选应用第二阶段代理进行抛光。
3. **缓存层** – 记忆化相同提示/温度以节省 token。
4. **配置驱动编排器** – 从 YAML/JSON 加载实验设置。
5. **服务后端** – 用 Ray 或 MCP 代理包装代理以实现规模/隔离。
6. **可视化** – 添加 CLI/GUI 仪表板以实时检查进化。

## 13. 最小端到端示例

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

此示例镜像 `examples/highlevel_quick_start.py`，演示当 API 密钥存在时，使用真实 LLM 提供商运行进化循环所需的最少代码。

## 14. 结论

FM Agent 架构提供了一个分层方法：

- **核心原语** 允许对代理、评估器、策略和持久化进行深度定制。
- **高层 API** 加速常见用例，同时通过配置覆盖保持可扩展性。
- **后端**（本地、Ray、MCP）可以共存，实现从单机实验到面向服务部署的渐进扩展。

持续工作将专注于并行执行、精炼策略和更丰富的可观察性，同时保留此处建立的可组合接口。
