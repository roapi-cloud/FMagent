# FM-Agent

一个轻量级的进化编排框架，用于使用可插拔代理、评估器和选择/变异策略迭代改进生成的工件（计划、代码草图、设计文档、事件剧本、质量改进路线图等）。这个分支原型受[baidubce/FM-Agent](https://github.com/baidubce/FM-Agent)的启发并适应其概念；非常感谢原作者开源他们的研究和设计见解。

## 功能特性

### 核心功能
- **异步编排器**：具有超时 + 重试和指数退避的智能编排
- **可插拔策略**：选择（Top-K、多样性感知）、基于DEAP的变异策略
- **多指标评估**：长度/关键词启发式 + 模拟LLM判断，具有复合评分
- **持久存储**：JSONL持久存储（可重启）加上内存存储
- **嵌入系统**：轻量级字符n-gram嵌入 + 多样性评分

### LLM集成
- **多模型支持**：通过`litellm`内置支持OpenAI、Anthropic、Gemini和Deepseek模型
- **离线模式**：干运行模式用于可重现测试，无需API密钥
- **多后端代理**：支持多种模型提供商的智能路由和负载均衡

### 多代理系统 🆕
- **SWE-Bench优化**：专门为GitHub问题解决优化的多代理架构
- **Supervisor协调**：智能协调problem_decoder、solution_mapper、problem_solver等角色
- **MAM工作流**：统一的Multi-Agent Manager方法
- **对话管理**：增强的多轮对话和上下文跟踪

### 工具系统 🆕
- **丰富工具集**：40+个专业工具覆盖文件操作、代码分析、shell命令等
- **安全审计**：Shell命令安全验证和路径保护
- **插件架构**：可扩展的插件系统支持自定义工具
- **容器支持**：Docker环境下的安全工具执行

### 开发者知识系统 🆕
- **问题分析**：结构化的bug报告和补丁分析
- **知识提炼**：从历史问题中提取可重用知识
- **案例库**：持久化的问题-解决方案知识库
- **指导问题**：智能生成问题解决指导

## 评估器系统

### 基础评估器
- **`LengthKeywordEvaluator`**：基于长度和关键词的启发式评估
- **`MockLLMJudgeEvaluator`**：模拟LLM判断的评估器
- **`CompositeEvaluator`**：组合多个评估器的复合评估

### LLM评估器
- **`OpenAILitellmEvaluator`**：OpenAI模型评估器
- **`AnthropicLitellmEvaluator`**：Anthropic模型评估器
- **`GeminiLitellmEvaluator`**：Gemini模型评估器
- **`DeepseekLitellmEvaluator`**：Deepseek模型评估器
- **`MultiModelLitellmEvaluator`**：多模型平均评估器

## 快速开始
```bash
pip install -r requirements.txt
python -m fm_agent.cli --rounds 2 --print-best --verbose
```

## 🆕 FM Agent CLI - 交互式编码助手

像Claude Code或OpenHands一样，FM Agent CLI提供交互式的命令行编码助手。

### 安装和启动

#### 方法1：直接运行（推荐）
```bash
# 克隆仓库
git clone https://github.com/roapi-cloud/FMagent.git
cd FMagent

# 安装依赖
pip install -r requirements.txt

# 启动CLI
python fm_agent_cli.py
```

#### 方法2：安装后运行
```bash
# 安装CLI
pip install -e .

# 启动CLI
fm-agent
# 或
fmagent
```

### CLI功能特性

- **🤖 多智能体支持**：集成SWE-Bench优化代理和通用多代理管理器
- **🛠️ 完整工具集成**：40+专业工具支持文件操作、代码分析、Shell命令等
- **💬 交互式对话**：自然语言任务描述，智能代码生成和修改
- **🔒 安全执行**：Shell命令审计和文件路径安全验证
- **📁 项目感知**：自动检测Git仓库和工作目录上下文

### 基本用法

#### 交互模式
```bash
python fm_agent_cli.py
```

启动后，你可以：
- 直接输入编码任务："Fix the bug in calculator.py"
- 使用命令：`cd <path>`, `pwd`, `ls`, `help`
- 输入`exit`或`quit`退出

#### 单任务模式
```bash
python fm_agent_cli.py --task "Add error handling to the login function"
```

#### 高级配置
```bash
# 使用不同的模型提供商（默认使用deepseek）
python fm_agent_cli.py --model-provider anthropic --model claude-3-5-sonnet-20241022

# 使用多代理管理器
python fm_agent_cli.py --agent-type multi_agent

# 启用dry-run模式（无需API密钥）
python fm_agent_cli.py --dry-run

# 详细日志
python fm_agent_cli.py --verbose
```

### 🔧 增强的诊断和错误处理

FM Agent CLI 提供了全面的诊断功能，帮助用户快速识别和解决问题：

#### API密钥状态检查
CLI 会自动检测和显示所有支持的 API 密钥状态：
```
🔍 API Key Status:
  • OpenAI: ✅ (20 chars)
  • Anthropic: ❌ (0 chars)
  • Gemini: ❌ (0 chars)
  • DeepSeek: ✅ (17 chars)
```

#### 模型兼容性验证
自动检查所选模型提供商是否有对应的 API 密钥：
```
🔧 Model Provider: deepseek
⚠️ Model provider 'deepseek' may not be compatible with available API keys.
Expected API key: DEEPSEEK_API_KEY
```

#### 调试模式
使用 `--debug-litellm` 启用详细的 API 调试信息：
```bash
python fm_agent_cli.py --debug-litellm --task "create hello.py"
```

#### Dry-run 模式选项
- `--dry-run auto` (默认): 自动检测 API 密钥
- `--dry-run true`: 强制启用演示模式
- `--dry-run false`: 强制启用实时模式（会警告缺失密钥）

#### 故障排除示例
```bash
# 诊断 API 连接问题
python fm_agent_cli.py --debug-litellm --task "test"

# 验证环境配置
python demo_diagnostics.py

# 运行诊断测试
python test_cli_diagnostics.py
```

### 支持的模型提供商

| 提供商 | 模型示例 | 环境变量 |
|--------|----------|----------|
| OpenAI | `gpt-4o`, `gpt-4o-mini` | `OPENAI_API_KEY` |
| Anthropic | `claude-3-5-sonnet-20241022` | `ANTHROPIC_API_KEY` |
| Google | `gemini-pro` | `GOOGLE_API_KEY` |
| Deepseek | `deepseek-chat` | `DEEPSEEK_API_KEY` |

### Dry-Run模式（无需API密钥）

FM Agent CLI支持dry-run模式，允许你在没有API密钥的情况下测试和演示CLI功能。CLI会自动从项目根目录加载`.env`文件中的环境变量。

```bash
# 启动dry-run模式
python fm_agent_cli.py --dry-run

# 或单任务模式
python fm_agent_cli.py --dry-run --task "Create a hello world function"
```

在dry-run模式下：
- ✅ 无需设置API密钥
- ✅ 所有CLI功能正常工作
- ✅ 显示模拟的代理响应
- ✅ 完整的交互式体验
- ✅ 安全演示和测试

当没有API密钥时，CLI会自动启用dry-run模式并显示相应提示。

#### 运行演示
```bash
# 运行完整演示脚本
python demo_cli.py
```

演示脚本会测试所有主要功能并验证CLI在dry-run模式下正常工作。

### 智能体类型

- **`swe_bench`** (默认)：SWE-Bench优化的GitHub问题解决代理
- **`multi_agent`**：通用多代理协调器
- **`single`**：直接LLM交互

### 使用示例

#### 修复代码问题
```
fm-agent> Fix the division by zero error in calculator.py
🤖 Processing task: Fix the division by zero error in calculator.py
📝 Agent Response:
The issue is in the `divide` function where there's no check for division by zero. Here's the fix:

```python
def divide(a, b):
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b
```

I've added a check to raise a ValueError when attempting to divide by zero.
```

#### 添加新功能
```
fm-agent> Add a new method to User class for password validation
🤖 Processing task: Add a new method to User class for password validation
📝 Agent Response:
I'll add a `validate_password` method to the User class that checks for:
- Minimum length of 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one digit

```python
def validate_password(self, password: str) -> bool:
    if len(password) < 8:
        return False
    if not any(c.isupper() for c in password):
        return False
    if not any(c.islower() for c in password):
        return False
    if not any(c.isdigit() for c in password):
        return False
    return True
```
```

#### 重构代码
```
fm-agent> Refactor the User class to use dataclasses
🤖 Processing task: Refactor the User class to use dataclasses
📝 Agent Response:
I'll refactor the User class to use the `dataclasses` module for cleaner code:

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class User:
    id: int
    username: str
    email: str
    password_hash: str
    created_at: datetime
    is_active: bool = True
    full_name: Optional[str] = None

    def validate_password(self, password: str) -> bool:
        # ... existing validation logic
```

This refactoring provides automatic `__init__`, `__repr__`, and `__eq__` methods.
```

### 内置命令

| 命令 | 描述 |
|------|------|
| `help` | 显示帮助信息 |
| `pwd` | 显示当前工作目录 |
| `ls` | 列出当前目录文件 |
| `cd <path>` | 切换工作目录 |
| `exit`/`quit`/`q` | 退出CLI |

### 高级功能

#### 项目上下文感知
CLI会自动检测：
- Git仓库信息和当前分支
- 项目结构和文件类型
- 依赖关系和配置

#### 安全执行
- Shell命令安全审计
- 文件路径越界检查
- 危险操作警告

#### 对话历史
- 保持多轮对话上下文
- 智能的任务关联
- 结果缓存和重用

## 可用代理

### 基础代理
- **`SimpleLocalAgent`**：简单的本地代理，用于演示和测试
- **`LitellmBaseGeneratingAgent`**：基础litellm生成代理

### LLM生成代理
- **`OpenAILlmGeneratingAgent`**：OpenAI GPT模型代理
- **`AnthropicLlmGeneratingAgent`**：Anthropic Claude模型代理
- **`GeminiLlmGeneratingAgent`**：Google Gemini模型代理
- **`DeepseekLitellmGeneratingAgent`**：Deepseek模型代理

### 多模型代理
- **`MultiBackendAgent`**：多模型后端代理，支持负载均衡和模型选择

### 多代理系统 🆕
- **`MultiAgentManager`**：通用多代理协调器
- **`SWEBenchAgent`**：SWE-Bench优化的GitHub问题解决代理

### 提供商自动检测
如果只设置了`DEEPSEEK_API_KEY`，示例和`main.py`将使用Deepseek模型（默认`deepseek-chat`）。
如果存在`OPENAI_API_KEY`（且Deepseek不存在），将使用OpenAI。您可以通过设置所需API密钥并保持其他未设置来强制提供商。
评估层通过`DeepseekLitellmEvaluator` / `OpenAILitellmEvaluator`镜像这一点。

### Deepseek生成
将您的`DEEPSEEK_API_KEY`添加到`.env`文件（参见`.env.example`）。然后：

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

示例用法：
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

## 🆕 多代理系统

FM-Agent支持先进的SWE-Bench优化的多代理架构，用于复杂GitHub问题解决和代码任务。

### 核心代理

#### SWEBenchAgent
专门为SWE-Bench任务优化的代理，具有增强的上下文处理和多轮对话管理。

**特性：**
- Supervisor工作流协调
- MAM (Multi-Agent Manager) 架构支持
- 增强的上下文预处理
- 代码块提取和分析
- 对话历史跟踪

```python
from fm_agent import SWEBenchAgent, AgentTaskSpec

agent = SWEBenchAgent(
    name="swe-agent",
    model="gpt-4o",
    agent_type="supervisor",  # 或 "mam"
    temperatures=(0.1,),
    max_tokens=4096,
    dry_run=False
)

task = AgentTaskSpec(
    task_id="issue-123",
    objective="修复calculator.py中的除零错误...",
    context={
        "repo_name": "my-repo",
        "issue_number": 123,
        "repo_root": "./",
        "test_files": ["test_calculator.py"],
        "relevant_files": ["calculator.py"]
    }
)

result = await agent.run(task)
```

#### MultiAgentManager
通用多代理协调器，可以编排多个专门代理。

**特性：**
- 灵活的代理角色配置
- 对话状态管理
- 错误处理和重试机制
- 结果聚合和后处理

### 代理架构

#### Supervisor工作流
1. **Supervisor**: 协调整个流程，决定调用哪个专门代理
2. **Problem Decoder**: 分析问题并生成问题陈述
3. **Solution Mapper**: 规划代码变更和解决方案策略
4. **Problem Solver**: 执行规划的变更
5. **Reviewer**: 验证实现的解决方案

#### MAM工作流
统一的将所有角色组合在一个协调系统中的多代理方法，适合复杂的问题解决任务。

### 测试和验证
```bash
# 测试多代理系统
python test_multi_agent_system.py

# 测试所有prompt
python test_all_prompts.py

# 查看prompt使用示例
python example_prompt_usage.py
```

有关详细文档，请参见[`docs/MULTI_AGENT_SYSTEM.md`](docs/MULTI_AGENT_SYSTEM.md)。

## 🆕 完整Prompt系统

FM-Agent提供完整的prompt系统，包含13个专门设计的prompt，支持各种AI任务场景。

### 多代理Prompt (6个)
- `ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT`: 协调多代理工作流
- `SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11`: SWE-Bench优化的高级问题分析
- `ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT`: 解决方案规划
- `ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT`: 代码实现
- `ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT`: 解决方案验证
- `ISSUE_RESOLVE_MAM_SYSTEM_PROMPT`: 统一多代理方法

### 上下文管理Prompt (1个)
- `RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT`: 解释搜索词相关性 (Template)

### 代理Prompt (1个)
- `TRAE_AGENT_SYSTEM_PROMPT`: 专家AI软件工程代理

### 开发者知识Prompt (5个)
- `DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT`: 问题和补丁分析
- `DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT`: 详细错误报告分析
- `DEV_KNOWLEDGE_SUMMARY_SYSTEM_PROMPT`: 知识提炼
- `DEV_KNOWLEDGE_SUMMARY_USER_PROMPT`: 综合问题总结生成
- `GUIDING_QUESTIONS_PROMPT`: 阶段指导问题提取

所有prompt都可以通过以下方式导入：
```python
from fm_agent.prompt import *  # 导入所有prompt
# 或
from fm_agent.prompt import TRAE_AGENT_SYSTEM_PROMPT, DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT  # 导入特定prompt
```

## YAML配置示例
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
使用以下命令运行：
```bash
python -m fm_agent.cli --config config.yaml --print-best
```

## 架构概述

### 核心组件
- **`FmOrchestrator`**：协调代理执行，每轮应用选择和变异策略
- **`GenericAgent`**：统一的代理接口协议
- **`AgentTaskSpec`**：任务规范数据结构
- **`Candidate`**：候选解决方案数据结构

### 存储系统
- **`InMemoryCandidateStore`**：内存存储，用于快速原型
- **`JsonlCandidateStore`**：JSONL持久存储，支持重启恢复

### 策略系统
- **`SelectionStrategy`**：选择父代（TopK, DiversityAwareTopK, RoundRobinSelection）
- **`MutationStrategy`**：产生新的AgentTaskSpec对象（DEAP位串引擎）
- **`Evaluator`**：返回EvaluatorResult的评估接口

### 嵌入系统
- **`char_ngram_embedding`**：轻量级字符n-gram嵌入
- **多样性评分**：基于嵌入的候选多样性计算

### 工具系统 🆕
- **40+专业工具**：覆盖文件操作、代码分析、shell命令等
- **插件架构**：可扩展的插件系统
- **安全审计**：Shell命令和路径安全验证
- **容器支持**：Docker环境下的工具执行

## 技术文档

### 核心文档
- [**技术报告**](docs/FMAgent_TechReport(1).pdf)：系统设计和架构规范
- [**问题处理流程**](docs/problem_handling_flow.md)：端到端问题解决流程
- [**接口设计**](docs/FM_AGENT_INTERFACE_DESIGN.md)：API接口规范

### 多代理系统 🆕
- [**多代理系统详解**](docs/MULTI_AGENT_SYSTEM.md)：多代理架构和使用指南
- [**Trae Agent流程**](docs/TRAE_AGENT_FLOW.md)：参考的单代理流程设计

### 工具系统 🆕
- [**工具目录**](docs/TOOLS_CATALOG.md)：完整工具列表和使用说明
- [**独立工具**](docs/STANDALONE_TOOLS.md)：独立运行的工具说明
- [**查询接口设计**](docs/QUERY_INTERFACE_DESIGN.md)：查询接口规范

### 其他文档
- [**MCP集成**](docs/MULTI_BACKEND_README.md)：多后端集成说明

## 工具系统详解 🆕

FM-Agent实现了完整的工具生态系统，支持各种开发和分析任务。

### 核心工具分类

#### 文件和编辑工具
- **`edit_tool.py`**：通用文件编辑工具
- **`json_edit_tool.py`**：JSON文件编辑工具
- **`file_view_tool.py`**：文件查看工具
- **`view_directory_tool.py`**：目录浏览工具

#### Shell和系统工具
- **`bash_tool.py`**：Bash命令执行工具
- **`shell_cmd_tool.py`**：Shell命令工具
- **`unified_shell_tool.py`**：统一Shell工具接口
- **`shell_security.py`**：Shell安全审计

#### 代码分析工具
- **`python_structure_tool.py`**：Python代码结构分析
- **`search_tool.py`**：代码搜索工具
- **`git_tools_tool.py`**：Git操作工具

#### 知识和向量工具
- **`vector_tool.py`**：向量搜索和存储
- **`case_tool.py`**：案例知识库工具
- **`ckg_tool.py`**：代码知识图谱工具
- **`dev_knowledge_tool.py`**：开发者知识工具

#### 工作流工具
- **`sequential_thinking_tool.py`**：顺序思考工具
- **`task_done_tool.py`**：任务完成工具
- **`patch_workflow.py`**：补丁工作流工具

### 架构特性

#### 插件系统
```
fm_agent/tools/plugins/
├── base.py           # 插件基类
├── history.py        # 历史记录插件
├── lint.py          # 代码检查插件
└── security.py      # 安全插件
```

#### 安全特性
- **命令黑名单**：防止危险Shell命令执行
- **路径验证**：确保文件操作安全
- **审计日志**：完整的操作记录

#### 持久化存储
- **SQLite数据库**：CKG和案例库持久化
- **向量数据库**：ChromaDB集成
- **JSON存储**：配置文件和元数据

### 使用示例

#### 基本工具使用
```python
from fm_agent.tools.edit_tool import EditTool

editor = EditTool()
result = await editor.execute("replace", {
    "file_path": "example.py",
    "old_string": "old_code",
    "new_string": "new_code"
})
```

#### 插件系统
```python
from fm_agent.tools.plugins import HistoryPlugin, LintPlugin

# 使用插件增强工具
editor = EditTool()
editor.add_plugin(HistoryPlugin())
editor.add_plugin(LintPlugin())
```

#### 安全Shell执行
```python
from fm_agent.tools.unified_shell_tool import UnifiedShellTool

shell = UnifiedShellTool()
result = await shell.execute("ls -la")  # 安全的命令执行
```

### 工具开发

创建新工具的步骤：
1. 继承 `BaseTool` 类
2. 实现 `execute()` 方法
3. 定义工具参数schema
4. 添加到工具注册表

```python
from fm_agent.tools.base import BaseTool

class MyCustomTool(BaseTool):
    def get_name(self) -> str:
        return "my_custom_tool"
    
    async def execute(self, arguments: dict) -> dict:
        # 实现工具逻辑
        return {"result": "success"}
```

## 测试

### 核心测试
```bash
# 运行所有测试
pytest -q

# 详细测试输出
pytest -v

# 带覆盖率测试
pytest --cov=fm_agent
```

### 专项测试
```bash
# 多代理系统测试
python test_multi_agent_system.py

# Prompt系统测试
python test_all_prompts.py

# Prompt使用示例
python example_prompt_usage.py
```

### 关键测试用例
- **`test_store_jsonl.py`**：持久性存储往返测试
- **`test_retry_orchestrator.py`**：重试逻辑测试
- **`test_fm_agent.py`**：核心功能测试
- **`test_multi_agent_system.py`**：多代理系统集成测试
- **`test_all_prompts.py`**：Prompt系统验证测试

## 路线图

### 已完成 ✅
- **多代理系统**：SWE-Bench优化的多代理架构
- **完整Prompt系统**：13个专门设计的prompt
- **工具生态系统**：40+专业工具和插件架构
- **安全特性**：Shell审计和路径验证
- **持久化存储**：多种存储后端支持
- **开发者知识系统**：问题分析和知识提炼

### 进行中 🚧
- **性能优化**：Token成本控制和上下文管理
- **监控系统**：指标收集和可视化
- **扩展集成**：更多LLM提供商支持

### 计划中 📋
- **分布式执行**：Ray后端支持并行处理
- **高级评估**：语义嵌入和多目标优化
- **Web界面**：用户友好的管理界面
- **插件市场**：社区贡献的工具和代理
- **企业特性**：权限控制和审计日志

## 许可证
根据[Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0)许可。
