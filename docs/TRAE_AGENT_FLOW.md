# Trae Agent 流程与扩展总览文档

> 目的：统一说明 `TraeAgent` 的核心执行流程、组件关系、时序、工具调用、Docker/MCP 差异、以及未来与 FM 多智能体编排的融合方式，便于新开发者快速上手并扩展。

---
## 目录
1. 总体架构概览  
2. 关键对象与职责  
3. 主执行循环流程  
4. 时序图（Mermaid）  
5. 工具调用机制  
6. Docker 模式差异  
7. MCP 工具扩展流程  
8. 状态机说明  
9. 与 FM Orchestrator 的集成  
10. 性能与扩展关注点  
11. 错误与重试策略  
12. 指标与监控  
13. 开发调试建议  
14. 常见问题（FAQ）  
15. 后续路线图  

---
## 1. 总体架构概览
```
+---------------- CLI (click) ----------------+
| 解析参数 / 读取任务 / run & interactive 模式 |
+------------------------+-------------------+
                         |
                         v
                 +---------------+
                 |  Config(YAML) |
                 +-------+-------+
                         |
                解析模型/工具/步数等配置
                         v
                 +---------------+
                 |   TraeAgent   |
                 +-------+-------+
                         |
          +--------------+--------------+
          |                             |
   +-------------+               +-------------+
   | ToolExecutor|               | LLM Client  |
   +------+------+               +------+------+
          |                             |
   registers tools                 chat(messages, tools schema)
          |                             |
   +------+------+               +------+------+
   |  Tools:*  |<--bash/edit/json/sequentialthinking/task_done/MCP注入
   +-----------+               |
                               v
                      +------------------+
                      |TrajectoryRecorder|
                      +------------------+
```

---
## 2. 关键对象与职责
| 对象 | 职责 | 备注 |
|------|------|------|
| CLI(`cli.py`) | 解析命令行、加载配置、实例化 Agent | 支持 run / interactive / tools / show_config |
| Config | 解析 YAML / JSON 生成模型与 Agent 配置 | 支持多 provider、动态 override |
| TraeAgent | 组合 LLM + 工具 + 步骤循环 | 继承 BaseAgent，实现特定完成判定逻辑 |
| BaseAgent | 通用执行骨架（循环/工具调用/记录） | 子类覆写 new_task / completion 判定 |
| LLMClient | 与底层模型通信，组装 tool schemas | 支持并行 tool calls / usage 统计 |
| ToolExecutor | 调用具体工具、并发策略 | 支持顺序/并行执行 & 结果聚合 |
| Tools | 具体操作（bash编辑/json编辑/思考/完成） | 可扩展领域工具或 MCP 动态工具 |
| DockerToolExecutor | 将部分工具转入容器执行 | 隔离文件系统与依赖环境 |
| TrajectoryRecorder | 记录对话与工具使用轨迹 | 支持回放/分析 |
| MCPClient | 发现外部 MCP 服务并注入工具 | 允许跨进程/跨语言扩展 |

---
## 3. 主执行循环流程
### 步骤摘要
1. CLI 读取任务 & 配置，创建 `TraeAgent`。
2. `new_task()`：构造 system + user 初始消息；准备工具；启动轨迹录制。
3. `execute_task()`：循环 `1..max_steps`：
   - 调用 LLM（带工具 schema）。
   - 如果返回工具调用：执行工具 → 注入结果 → 可选反思。
   - 如果无工具调用：检查是否结束；否则提示继续。
4. 达成完成条件或步数用尽：写入 diff / finalize 轨迹。
5. 输出结果（成功/失败原因）。

### 伪代码
```python
for step in range(1, max_steps+1):
    response = llm.chat(messages, tools_schema)
    if response.tool_calls:
        results = tool_executor.execute(tool_calls)
        messages += wrap_tool_results(results)
        reflection = reflect(results)
        if reflection: messages.append(reflection)
    else:
        if completion_signaled(response):
            success = True; break
        else:
            messages.append(UserMsg("未完成，请继续"))
```

---
## 4. 时序图（Mermaid）
```mermaid
sequenceDiagram
    participant U as User/CLI
    participant A as TraeAgent
    participant L as LLM Client
    participant TE as ToolExecutor
    participant T as Tool(s)
    participant TR as TrajectoryRecorder

    U->>A: new_task()
    A->>TR: start_recording
    loop steps
        A->>L: chat(messages, tool schema)
        L-->>A: llm_response(tool_calls?)
        alt has tool_calls
            A->>TE: execute(tool_calls)
            TE->>T: run
            T-->>TE: ToolResult
            TE-->>A: [ToolResult]
            A->>A: append tool results
            A->>A: optional reflection
        else no tool_calls
            A->>A: check completion
        end
        A->>TR: record step
    end
    A->>TR: finalize
    A-->>U: summary
```

---
## 5. 工具调用机制
1. LLM 返回 `tool_calls`（包含 name + arguments JSON）。
2. `ToolExecutor` 标准化名称（小写+去下划线） → 映射到实例。
3. 调用 `tool.execute(arguments)`。
4. 结果封装为 `ToolResult`：`success / result / error`。
5. 追加到会话上下文作为新的 user message（工具输出语义上是“环境反馈”）。
6. 可选：`reflect_on_result()` 为失败工具产出“反思提示”。

---
## 6. Docker 模式差异
| 维度 | 普通模式 | Docker 模式 |
|------|----------|-------------|
| 工具执行 | 直接本地执行 | 通过 `DockerToolExecutor` 进入容器 |
| 环境隔离 | 无 | 文件系统、依赖、网络可控 |
| 构建步骤 | 无 | 初次运行自动 PyInstaller 打包工具二进制 |
| 性能 | 无容器开销 | 轻微额外启动 & I/O 开销 |

流程：
```
CLI 参数含 --docker-* → 检查 & 构建工具二进制 → 启动容器 → ToolExecutor 替换 → 循环执行
```

---
## 7. MCP 工具扩展流程
1. 配置文件中定义 `mcp_servers` & `allow_mcp_servers`。
2. `initialise_mcp()` → 遍历允许的服务：
   - 建立连接 → Discover → 注册远程工具（作为普通 Tool 加入）。
3. LLM 直接能使用 MCP 注入工具，与本地工具无差别。
4. 任务结束 `cleanup_mcp_clients()` 断开连接。

---
## 8. 状态机说明
### AgentExecution 状态
```
INIT -> RUNNING -> (COMPLETED | ERROR)
```
### Step 状态
```
THINKING -> (CALLING_TOOL -> REFLECTING?) -> COMPLETED | ERROR
```
### 完成判定
- `llm_indicates_task_completed()`：判断 LLM 返回是否显式完成（或特定工具调用：`task_done`）。
- `_is_task_completed()`：若 `must_patch` 需验证 git diff 非空。

---
## 9. 与 FM Orchestrator 的集成
未来 `FmOrchestrator` 可通过适配器调用多个 `TraeAgent`：
```
FmOrchestrator
  - cold_start(): 多 TraeAgent 并发生成初始候选
  - evolve_round(): 根据评分挑父代 -> 生成新任务 -> 再调用 run
  - 统一 evaluator / candidate store / 多样性策略
```
适配方式：封装 `TraeAgentAdapter` 实现通用接口 `GenericAgent`，暴露 `run()`，返回 Candidate 列表。

---
## 10. 性能与扩展关注点
| 领域 | 当前情况 | 可优化方向 |
|------|----------|------------|
| Token 成本 | 无统一预算 | 收集 usage 聚合统计，动态裁剪上下文 |
| 工具调用延迟 | 顺序/简单并行 | 失败快速重试；引入超时 | 
| 上下文长度 | 线性增长 | 截断历史工具输出；归纳 summarization |
| 多任务并发 | 单 Agent / 单循环 | 多 Agent 实例 + 事件队列 | 
| 多样性提升 | 无 | 嵌入聚类 / 变异探索策略 |

---
## 11. 错误与重试策略
| 类型 | 触发点 | 策略 |
|------|--------|------|
| LLM 超时 | 网络/服务端慢 | 降级模型 / 重试(指数退避) |
| 工具失败 | 脚本报错/权限问题 | 记录 error → 反思提示 → 重新参数化 |
| 空补丁 | `must_patch=true` 但 diff 为空 | 提醒继续修改 / 强制再尝试 |
| MCP 断开 | 网络/服务宕机 | 跳过该工具并告警 |

---
## 12. 指标与监控
| 指标 | 说明 |
|------|------|
| steps_used | 实际使用步数 |
| tool_calls_total | 所有工具调用次数 |
| tool_failure_rate | 失败数 / 总调用 |
| avg_latency_per_step | 单步耗时均值 |
| token_prompt / token_completion | Token 使用情况 |
| success_rate | 成功任务比例 |
| patch_size | 代码改动行数 (diff 简化统计) |

集成建议：封装一个 MetricsEmitter（stdout / Prometheus / OpenTelemetry）。

---
## 13. 开发调试建议
- 使用 `--console-type rich` 观测逐步状态变化。
- 在小任务上减少 `max_steps` 提升迭代速度。
- 打开模型低温度进行 deterministic 重放。
- 工具开发：先单独运行 `python trae_agent/tools/edit_tool_cli.py` 验证参数。
- 轨迹定位：查看自动生成的 trajectory JSON / markdown（若实现）。

---
## 14. 常见问题（FAQ）
**Q: 为什么没有触发工具调用？**  
A: 检查 system prompt 是否明确介绍工具；模型是否支持 tool calling；工具 schema 是否注册。

**Q: Docker 模式首次很慢？**  
A: PyInstaller 打包耗时正常，后续缓存会加速。

**Q: 修改了工具代码但容器里无效？**  
A: 需删除 `trae_agent/dist` 重新触发构建或手动 rebuild 容器。

**Q: 如何添加新工具？**  
A: 在 `tools_registry` 注册 → 实现 `get_name()/get_parameters()/execute()`。

**Q: 如何限制工具危险命令？**  
A: 在 bash tool 内增加白名单/黑名单过滤逻辑或使用 seccomp/隔离容器。

---
## 15. 后续路线图
| 阶段 | 目标 | 说明 |
|------|------|------|
| v0.1 | 稳定单 Agent 开发体验 | CLI + 工具 + 轨迹 |
| v0.2 | 多 Agent 原型 | Orchestrator + Candidate Store |
| v0.3 | Ray/MCP 后端 | 异构扩展与远程执行 |
| v0.4 | 进化策略集 | 多样性采样 / 精英保留 / 迁徙 |
| v0.5 | Dashboard & Metrics | 实时可视化 + 指标系统 |
| v1.0 | 平台化 | 权限 / 配额 / 任务队列 / 成本控制 |

---
**附录建议**：可在后续添加 `examples/` 目录，放置最小任务脚本与轨迹展示。
