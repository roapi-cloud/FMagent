# 问题处理流程最终文档

> 目的：整合问题处理相关流程，统一展示输入处理、监督者分流、子模块协作、人类反馈、审查节点（reviewer）、MAM 节点以及工具代理之间的协同关系，为多智能体编排与落地实现提供清晰蓝图。

---
## 目录
1. 总览与角色映射  
2. 核心问题解决流程（图1）  
3. 审查节点与工具环路（图2）  
4. Issue Resolve Graph 联动关系（图3）  
5. MAM 节点与守护逻辑  
6. 执行要点与实现建议

---
## 1. 总览与角色映射
| 流程节点 | 在 Trae Agent 体系中的映射 | 核心职责 |
|----------|----------------------------|-----------|
| `_start_` | CLI / 任务入口 (`main.py`, `cli.py`) | 接收任务描述、上下文配置、运行参数 |
| `input_handler` | `TraeAgent.new_task()`、`Config` 模块 | 标准化任务输入、加载工具/模型配置、初始化轨迹 |
| `supervisor` | `TraeAgent.execute_task()` 主循环 | 协调 LLM 调用、调度子模块、维持状态机 |
| `problem_decoder` | LLM 思考链 / `llm_agent.py` | 将任务解析为可执行目标、提出约束与假设 |
| `solution_mapper` | 策略层（`strategies.py`）/ 任务分解器 | 把解析结果映射到工具调用或子任务 |
| `problem_solver` | 工具执行层（`tool_executor`, `fm_agent.tools.standalone`） | 实际改写代码、执行命令、生成产出 |
| `human_feedback` | 人类审阅 / `TrajectoryRecorder` 输出 | 汇总结果并接受人工更新、提供显式完成信号 |
| `reviewer_node` | 监督代理（可为人类或自动化 Reviewer） | 检查代理输出、触发回退或通过 |
| `agent` | LLM 代理（`llm_agent.py`) | 与工具对话、形成候选方案 |
| `tools` | 注册工具、MCP 注入工具 | 执行具体操作、返回结构化结果 |
| `mam_node` | MAM 守护模块（监控与对齐） | 护航关键环节，确保输入输出安全、对齐标准 |
| `issue_resolve_graph` | 问题解决图整体 | 串联所有节点形成闭环 |
| `_end_` | `task_done` 工具 / `llm_indicates_task_completed()` | 任务完成、生成总结并持久化轨迹 |

---
## 2. 核心问题解决流程（图1）
下图展示了从任务启动到人类反馈的标准问题解决流程：

```mermaid
flowchart TD
    start(("_start_"))
    input(["input_handler\n输入处理"])
    supervisor{{"supervisor\n监督者"}}
    decoder(["problem_decoder\n问题解码器"])
    mapper(["solution_mapper\n解决方案映射器"])
    solver(["problem_solver\n问题解决器"])
    feedback(["human_feedback\n人类反馈"])
    end(("_end_"))

    start --> input --> supervisor
    supervisor --> decoder
    supervisor --> mapper
    supervisor --> solver
    decoder --> feedback
    mapper --> feedback
    solver --> feedback
    feedback --> end
```

### 流程解读
1. **输入处理**：标准化任务描述、载入配置、准备工具签名。失败时应回滚到 `_start_` 并提示补充输入。  
2. **监督分流**：`supervisor` 评估上下文，决定是否需要探索、调用工具或直接生成答案。  
3. **三路并行**：
   - `problem_decoder`：进一步解析背景、拆解目标。
   - `solution_mapper`：匹配已有策略或历史案例。
   - `problem_solver`：落地执行，直接与工具层交互。
4. **人类反馈**：聚合前述模块的输出，生成摘要、差异、风险提示，并等待人类确认或追加指示。

### 核心契约（Contract）
- **输入**：任务描述、上下文（代码、配置、数据）。
- **输出**：结构化解决方案（diff、报告、指标）及反馈摘要。
- **成功条件**：人类反馈确认或系统检测到完成信号。
- **异常处理**：若任一路径失败，`supervisor` 需触发重试或重新分解。

---
## 3. 审查节点与工具环路（图2）
在问题解决主干外，`reviewer_node` 为关键的质量闸点：

```mermaid
flowchart TD
    reviewer{{"reviewer_node\n审查节点"}}
    start(("_start_"))
    agent(["agent\n代理"])
    tools[["tools\n工具"]]
    end(("_end_"))

    reviewer -.-> start
    reviewer -.-> agent
    reviewer -.-> tools
    start --> agent --> tools --> end
```

### 审查职责
- **静态审查**：校验输入是否完整、是否触发 MAM 限制。
- **过程审查**：监控代理行为，必要时插入提示或回滚。
- **结果审查**：在 `_end_` 前复核产出，决定通过或返回重新执行。

### 与 Trae Agent 的结合
- 可实现为独立的 Reviewer Agent，通过 `TrajectoryRecorder` 获取上下文，或由人类在 `human_feedback` 阶段介入。
- 建议通过 `reviewer_node` 输出标签化评价（合规、准确性、性能），方便后续指标积累。

---
## 4. Issue Resolve Graph 联动关系（图3）
`reviewer_node` 与主流程（Issue Resolve Graph）之间的交互如下：

```mermaid
flowchart TD
    reviewer{{"reviewer_node\n审查节点"}}
    subgraph IssueResolveGraph
        ir_start(("_start_"))
        input(["input_handler"])
        supervisor{{"supervisor"}}
        decoder(["problem_decoder"])
        mapper(["solution_mapper"])
        solver(["problem_solver"])
        feedback(["human_feedback"])
        ir_end(("_end_"))

        ir_start --> input --> supervisor
        supervisor --> decoder
        supervisor --> mapper
        supervisor --> solver
        decoder --> feedback
        mapper --> feedback
        solver --> feedback
        feedback --> ir_end
    end

    reviewer --> ir_start
    reviewer -.-> supervisor
    reviewer -.-> feedback
    ir_end --> reviewer
```

### 连接要点
1. **启动守护**：`reviewer_node` 在 `_start_` 前确认输入合法，必要时触发 MAM 检查。  
2. **过程指导**：对 `supervisor` 输出进行旁路审阅，例如检测无限循环、危险命令。  
3. **收尾确认**：`_end_` 后由审查节点归档结果、记录评审结论并通知下游系统。

---
## 5. MAM 节点与守护逻辑
MAM（Monitor & Alignment Module）用于守护关键链路，确保任务对齐与安全：

```mermaid
flowchart LR
    start(("_start_")) --> mam{{"mam_node"}}
    mam --> end(("_end_"))
    end -.-> input(["input_handler"])
```

### 功能说明
- **前置审查**：在任务开始前执行敏感性检测、权限校验。
- **对齐保障**：在结束节点对结果进行红线检查（合规、保密）。
- **回流触发**：若发现异常，回流至 `input_handler` 要求补充或修正。

可将 MAM 视为 Reviewer 的自动化子模块，亦可独立部署为监听守护进程（如利用 `mcp_tool` 注册远程审计服务）。

---
## 6. 执行要点与实现建议
### 6.1 状态与边界条件
- **空输入**：`input_handler` 必须拒绝空任务，要求补充上下文。
- **工具失败**：通过 `ToolResult` 标记失败并记录日志；`supervisor` 根据失败类型（可重试/致命）决定分支。
- **人类反馈缺失**：引入超时机制，长时间无反馈时可自动归档为待审状态。
- **循环保护**：`supervisor` 设置 `max_steps`，`reviewer_node` 监控迭代次数防止死循环。

### 6.2 度量与监控
- 复用 `TrajectoryRecorder` 与指标采集机制（参考 `TRAE_AGENT_FLOW.md` 第 12 节），新增 `reviewer_decision`, `mam_alerts` 指标。
- 在 `human_feedback` 阶段输出结构化 JSON，便于后续分析。

### 6.3 集成建议
- **与 Trae Agent**：保持 `BaseAgent` 架构不变，将 `reviewer_node`、`mam_node` 作为可选插件注入到执行循环前后钩子中。
- **与 FM Orchestrator**：在多智能体编排时，`reviewer_node` 可作为全局仲裁者，`issue_resolve_graph` 作为实际执行图，支持多候选并行评估。
- **工具扩展**：在 `tools/` 下新增领域工具时，务必在 `solution_mapper` 中声明可匹配场景，以便自动路由。

### 6.4 相邻改进（Proactive Extras）
- **文档交叉引用**：在 `README.md` 或 `docs/TRAE_AGENT_FLOW.md` 中添加指向本流程文档的链接，方便新人导航。
- **策略模板**：为 `solution_mapper` 补充常见模式模板（如漏洞修复、重构、文档撰写）。
- **自动评审脚本**：实现 `reviewer_node` 的脚本化版本，复用 `tests/` 框架进行离线审查。

---
## 结论
本文档汇总了问题处理流程的关键节点与交互关系，并与现有 Trae Agent 架构对齐。通过将 `reviewer_node`、`mam_node`、`issue_resolve_graph` 有机结合，可实现多层把关、闭环反馈的稳健问题解决体系，为 FM Agent 平台化演进奠定基础。
