# FM Agent 多智能体系统

> 状态：v1.0 - 已实现完整的多智能体架构
> 范围：`src/fm_agent/llm_agent.py`（MultiAgentManager、SWEBenchAgent类）

## 核心特性

### 🏗️ **架构设计**
- **双重架构**：Supervisor工作流 + MAM统一方法
- **角色分工**：问题解码器、解决方案映射器、问题解决者、审查者
- **对话管理**：完整的对话历史跟踪和上下文传递
- **错误处理**：最大尝试次数限制和优雅降级
- **SWE-Bench优化**：专门针对GitHub问题解决的增强处理

### 📊 **系统统计**
- **智能体类型**：2种主要架构（Supervisor、MAM）
- **角色数量**：5个专业化角色
- **提示模板**：13个专用提示模板
- **集成模型**：支持所有litellm兼容的LLM

## 智能体类型

### 1. SWEBenchAgent

专门为SWE-Bench任务优化的智能体，具有增强的上下文处理和多轮对话管理。

**核心特性：**
- Supervisor工作流协调
- MAM架构支持
- GitHub问题的增强上下文预处理
- 代码变更提取的后处理
- 尝试次数限制和错误处理

**使用方法：**
```python
from fm_agent import SWEBenchAgent

agent = SWEBenchAgent(
    name="swe-agent",
    model="gpt-4o",
    agent_type="supervisor",  # 或 "mam"
    temperatures=(0.1,),
    max_tokens=8192,
    dry_run=False
)

result = await agent.run(task_spec)
```

### 2. MultiAgentManager

通用多智能体协调器，可以编排多个专业化智能体。

**架构特点：**
- Supervisor：协调problem_decoder、solution_mapper和problem_solver智能体
- MAM：对复杂任务使用统一的智能体方法

## 智能体角色

### Supervisor工作流
1. **问题解码器**：分析问题并生成问题陈述
2. **解决方案映射器**：规划代码变更和解决方案策略
3. **问题解决者**：执行规划的变更
4. **审查者**：验证实现的解决方案

### MAM工作流
统一的智能体方法，将所有角色组合在一个协调系统中。

## 提示系统

系统使用`prompt/`目录中的专用提示：

### 多智能体提示
- `ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT`：协调多智能体工作流
- `SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11`：SWE-Bench的高级问题分析
- `ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT`：解决方案规划
- `ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT`：代码实现
- `ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT`：解决方案验证
- `ISSUE_RESOLVE_MAM_SYSTEM_PROMPT`：统一的智能体方法

### 上下文管理提示
- `RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT`：解释搜索词的文件相关性

### 开发者知识提示
- `DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT`：问题和补丁分析
- `DEV_KNOWLEDGE_SUMMARY_SYSTEM_PROMPT`：知识提炼
- `GUIDING_QUESTIONS_PROMPT`：阶段指导问题提取

## 工作流详解

### Supervisor工作流
```python
# 1. Supervisor决定下一个智能体
supervisor_response = await self._call_agent("supervisor", task, instruction)

# 2. 提取下一个要调用的智能体
next_agent = self._extract_next_agent(supervisor_response)

# 3. 调用指定智能体
if next_agent in ["problem_decoder", "solution_mapper", "problem_solver"]:
    agent_response = await self._call_agent(next_agent, task, supervisor_response)

# 4. 继续迭代直到完成或失败
```

### MAM工作流
```python
# 1. 调用问题解决者
issue_resolver_response = await self._call_agent("mam", task, "调用问题解决者")

# 2. 调用审查者
reviewer_response = await self._call_agent("mam", task, f"审查者检查: {issue_resolver_response}")

# 3. 完成任务
final_response = await self._call_agent("mam", task, f"完成任务: {reviewer_response}")
```

## SWE-Bench特殊处理

### 预处理
```python
def _preprocess_swe_task(self, task: AgentTaskSpec) -> AgentTaskSpec:
    # 添加SWE-Bench特定上下文
    context = task.context.copy()
    context["issue_description"] = task.objective
    context["repo_root"] = "./"
    context["guiding_questions"] = "..."
    return AgentTaskSpec(...)
```

### 后处理
```python
def _postprocess_swe_result(self, result: AgentRunResult, task: AgentTaskSpec) -> AgentRunResult:
    # 提取代码块
    code_blocks = re.findall(r'```.*?\n(.*?)```', final_candidate.content, re.DOTALL)
    final_candidate.metadata["extracted_code_blocks"] = code_blocks
    final_candidate.metadata["has_code_changes"] = len(code_blocks) > 0
    return result
```

## 测试和验证

### 运行测试
```bash
# 运行多智能体系统测试
python test_multi_agent_system.py
```

这将在dry-run模式下测试SWE-Bench和MAM架构。

### 单元测试
```python
# 测试Supervisor工作流
agent = MultiAgentManager(name="test", model="gpt-4", agent_type="supervisor", dry_run=True)
result = await agent.run(task)

# 测试MAM工作流
agent = MultiAgentManager(name="test", model="gpt-4", agent_type="mam", dry_run=True)
result = await agent.run(task)

# 测试SWE-Bench智能体
agent = SWEBenchAgent(name="test", model="gpt-4", dry_run=True)
result = await agent.run(task)
```

## 配置选项

### 环境变量
- `OPENAI_API_KEY`：实际API调用所需（dry-run模式不需要）

### 智能体参数
- `agent_type`："supervisor" 或 "mam"
- `max_attempts`：最大重试次数（默认：5用于SWEBenchAgent，3用于MultiAgentManager）
- `temperatures`：不同尝试的温度元组
- `dry_run`：启用dry-run模式，无需API调用即可测试

## 集成和兼容性

多智能体系统与现有FM-Agent架构完全集成：

- ✅ 兼容现有工具系统
- ✅ 使用相同的`AgentTaskSpec`接口
- ✅ 返回增强元数据的`AgentResult`
- ✅ 支持对话历史跟踪
- ✅ 保持向后兼容性

## 性能优化

针对SWE-Bench任务的优化：

- **增强上下文预处理**：提取问题描述和仓库信息
- **代码块提取和分析**：自动识别代码变更
- **对话状态管理**：维护多轮对话上下文
- **错误处理和重试逻辑**：优雅的失败恢复
- **结果后处理**：为评估准备结构化输出

## 监控和调试

### 对话历史跟踪
```python
# 每个智能体的响应都会记录在对话历史中
self.conversation_history.append({
    "agent": agent_role,
    "response": agent_response,
    "timestamp": time.time()
})
```

### 元数据丰富
```python
candidate.metadata = {
    "agent": self.name,
    "model": self.model,
    "agent_type": self.agent_type,
    "conversation_history": self.conversation_history,
    "extracted_code_blocks": code_blocks,
    "has_code_changes": bool(code_blocks)
}
```

## 扩展开发

### 添加新角色
```python
# 在__post_init__中添加新提示
self.prompts["new_role"] = NEW_ROLE_SYSTEM_PROMPT

# 在_extract_next_agent中添加识别逻辑
if "new_role" in response_lower:
    return "new_role"
```

### 自定义工作流
```python
async def _run_custom_workflow(self, task: AgentTaskSpec) -> AgentRunResult:
    # 实现自定义多智能体编排逻辑
    pass
```

## 路线图

### 已完成 ✅
- [x] Supervisor和MAM架构实现
- [x] SWE-Bench专用优化
- [x] 完整的提示系统集成
- [x] 对话历史和上下文管理
- [x] 错误处理和重试机制

### 进行中 🚧
- [ ] 工具集成（文件操作、代码执行）
- [ ] 性能指标收集
- [ ] 自定义角色配置

### 计划中 📋
- [ ] 增强错误恢复
- [ ] 智能体性能分析
- [ ] 分布式多智能体执行
- [ ] 学习型智能体选择