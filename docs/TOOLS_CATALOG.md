# FM Agent 工具大全# FM Agent 工具大全（首版）



> 状态：v1.0 - 已实现完整的工具生态系统> 状态：Draft v0.1  （目标：形成统一视图，支持后续合并、评测、增强插件化）

> 范围：`src/fm_agent/tools`（含子目录 `standalone/`, `case/`, `ckg/`, `vector/`）> 

> 范围：`src/fm_agent/tools`（含子目录 `standalone/`）

## 核心特性

---

### 🏗️ **架构设计**## 目录

- **统一接口**：所有工具基于 `BaseTool` 抽象类1. 综述

- **插件系统**：可扩展的插件架构（历史、Lint、安全）2. 分类索引（速览）

- **异步支持**：原生异步执行，支持并发操作3. 核心抽象与两套体系对比

- **安全审计**：Shell命令和文件操作的安全验证4. 文件 / 文本编辑家族

- **容器支持**：Docker环境下的安全工具执行5. JSON 专用编辑工具

6. Shell / 系统执行工具

### 📊 **工具统计**7. 代码知识与结构分析工具

- **总工具数**：40+ 个专业工具8. 思考规划与任务控制工具

- **分类**：8大类工具体系9. 执行策略（Docker 等）

- **插件**：4个核心增强插件10. 增强插件（历史、Lint 等规划）

- **后端支持**：多种存储和向量后端11. 重复项与合并/保留策略决议

12. 新工具接入规范

## 工具分类索引13. 评测与对比路线（Roadmap）

14. 后续 Roadmap & TODO

### 1. 文件和编辑工具

| 工具名 | 功能 | 特性 | 状态 |---

|--------|------|------|------|## 1. 综述

| `edit_tool` | 通用文件编辑 | view/create/str_replace/insert | ✅ 活跃 |当前仓库内存在两套工具入口：

| `json_edit_tool` | JSON文件编辑 | JSONPath精准操作 | ✅ 活跃 |- `tools/`：围绕 `Tool` 抽象（`base.py`）的统一现代化实现，适配更通用的 Agent 架构（Trae）。

| `file_view_tool` | 文件查看 | 智能截断和行号显示 | ✅ 活跃 |- `tools/standalone/`：面向独立运行器（`runner.py` + `registry.py`）的轻量工具集，强调最小依赖、快速调用，模块路径为 `fm_agent.tools.standalone`。

| `view_directory_tool` | 目录浏览 | 树状结构显示 | ✅ 活跃 |

| `oh_editor_tool` | 增强编辑器 | 历史+Lint+安全路径 | ✅ 活跃 |> 目录整合路线：已完成首次收敛，将原独立目录迁移至 `tools/standalone/`，共用一个包命名空间；后续迭代会继续抽象公共逻辑，统一入口并为 CLI 提供轻量包装。



### 2. Shell和系统工具> 历史说明：`tool_set/` 曾提供 LangChain / LangGraph 风格封装，现已完全下线，所有能力已合并到上述两套体系。

| 工具名 | 功能 | 特性 | 状态 |

|--------|------|------|------|目标：

| `bash_tool` | 持久Bash会话 | 交互式命令执行 | ✅ 活跃 |0. 保持核心工具栈零 LangChain / LangGraph 运行时依赖。

| `shell_cmd_tool` | 一次性Shell | 简单命令执行 | ✅ 活跃 |1. 收敛重复功能（尤其是文本编辑、shell 执行）。

| `unified_shell_tool` | 统一Shell接口 | 标准化Shell操作 | ✅ 活跃 |2. 保留对比价值的“并行实现”（如 JSON 专用 vs 通用文本替换、持久 Bash vs 一次性 Shell）。

| `shell_security` | 安全审计 | 命令验证和日志 | ✅ 活跃 |3. 抽象“编辑内核 + 可选增强插件”模型，减少维护成本。

4. 制定统一参数/错误风格 & 返回结构规范，便于前端/Agent 编排层稳定消费。

### 3. 代码分析工具

| 工具名 | 功能 | 特性 | 状态 |---

|--------|------|------|------|## 2. 分类索引（速览）

| `python_structure_tool` | Python结构分析 | AST解析和结构提取 | ✅ 活跃 || 分类 | 工具名 | 所在目录 | 描述 | 状态 |

| `ckg_tool` | 代码知识图谱 | Tree-sitter + SQLite | ✅ 活跃 ||------|--------|----------|------|------|

| `search_tool` | 代码搜索 | 文本和语义搜索 | ✅ 活跃 || 文本编辑 | `str_replace_based_edit_tool` | tools | 通用编辑（view/create/str_replace/insert） | 活跃 |

| `git_tools_tool` | Git操作 | 版本控制集成 | ✅ 活跃 || 文本编辑 | `oh_editor` | tools/standalone | 增强版：历史+Lint+安全路径 | 保留（插件化来源） |

| JSON 编辑 | `json_edit_tool` | tools | JSONPath 精准操作 view/set/add/remove | 活跃 |

### 4. 知识和向量工具| Shell 会话 | `bash` | tools | 持久交互 Bash，会话可 restart | 活跃 |

| 工具名 | 功能 | 特性 | 状态 || Shell 一次性 | `run_shell_cmd` | tools/standalone | 简单执行 + 超时 | 保留 |

|--------|------|------|------|| 代码知识 | `dev_knowledge` / `project_knowledge` / `knowledge_tools` | tools/standalone | 语义/知识型检索 | 待统一接口 |

| `vector_tool` | 向量搜索 | 语义相似性搜索 | ✅ 活跃 || 代码结构图谱 | `ckg_tool` | tools | Tree-sitter + SQLite AST 图谱查询 | 活跃 |

| `case_tool` | 案例知识库 | 问题-解决方案存储 | ✅ 活跃 || Python 结构 | `python_structure` | tools/standalone | Python 抽取（可能与 CKG 重叠） | 待评估融合 |

| `dev_knowledge_tool` | 开发者知识 | 知识提取和分析 | ✅ 活跃 || 搜索 | `search` | tools/standalone | 代码/文本检索 | 待纳入知识层组合 |

| `knowledge_tools_tool` | 知识工具集成 | 统一知识接口 | ✅ 活跃 || 历史 | `edit_history` | tools/standalone | 编辑历史存储 | 将抽象为插件 |

| Lint | `linter/` | tools/standalone | 代码差异规则分析 | 将抽象为插件 |

### 5. 工作流和控制工具| 思考规划 | `sequential_thinking_tool` | tools | 多步思考结构化输出 | 活跃 |

| 工具名 | 功能 | 特性 | 状态 || 任务标记 | `task_done_tool` | tools | 任务完成信号 | 活跃 |

|--------|------|------|------|| Docker 调度 | `docker_tool_executor` | tools | 工具调用路由到容器 | 活跃 |

| `sequential_thinking_tool` | 顺序思考 | 结构化推理过程 | ✅ 活跃 |

| `task_done_tool` | 任务完成 | 明确完成信号 | ✅ 活跃 |---

| `patch_workflow` | 补丁工作流 | 代码变更管理 | ✅ 活跃 |## 3. 核心抽象与两套体系对比

| 维度 | tools/ (Trae Tool) | tools/standalone/ |

### 6. 执行和调度工具|------|--------------------|------------------|

| 工具名 | 功能 | 特性 | 状态 || 基础接口 | `Tool` 抽象：name/parameters/execute | 函数 + 注册表 |

|--------|------|------|------|| 生命周期 | 支持异步 / 资源关闭 | 简单同步/少量状态 |

| `docker_tool_executor` | Docker执行 | 容器化工具运行 | ✅ 活跃 || 状态管理 | 可在实例属性中维护（如 Bash 会话） | 依赖内部单例/对象 |

| `run.py` | 工具运行器 | 独立工具执行 | ✅ 活跃 || 错误模型 | `ToolExecResult(error, error_code)` | `ToolResult(ok, error)` |

| 迁移方向 | 作为统一核心 | 提供 shim 过渡 |

### 7. 插件系统

| 插件名 | 功能 | 挂载点 | 状态 |结论：后续对外“标准工具层”采用 `tools/` 模式；另外两个作为适配层/兼容桥段直至上层全部切换。

|--------|------|--------|------|

| `HistoryPlugin` | 编辑历史记录 | 编辑内核提交前 | ✅ 活跃 |---

| `LintPlugin` | 代码质量检查 | 编辑后结果前 | ✅ 活跃 |## 4. 文件 / 文本编辑家族

| `PathSecurityPlugin` | 路径安全验证 | 操作解析阶段 | ✅ 活跃 |### 4.1 共同需求

| `SecurityPlugin` | 安全审计 | 所有操作 | ✅ 活跃 |- 操作：view / create / str_replace / insert

- 精准 + 不破坏：需保证替换唯一性或失败显式返回

### 8. 后端和存储- 输出：行号标注 + 截断提示（避免超长）

| 组件 | 功能 | 实现 | 状态 |

|------|------|------|------|### 4.2 差异点

| `ChromaStore` | 向量存储 | ChromaDB集成 | ✅ 活跃 || 特性 | `TextEditorTool` | `oh_editor` | 历史 LangChain 实现（已下线） |

| `CKGDatabase` | 图谱存储 | SQLite持久化 | ✅ 活跃 ||------|------------------|------------|---------------------------|

| `FileCaseProvider` | 案例存储 | JSON文件存储 | ✅ 活跃 || 历史回滚 | 无 | 有（`FileHistoryManager`） | 间接（依赖 OHEditor） |

| `InMemoryBackend` | 内存向量 | 快速原型 | ✅ 活跃 || Lint 差异分析 | 无 | 有（可选启用或后缀触发） | 同上 |

| 路径安全 | 只做绝对路径校验 | root 越界防护 + 相对解析 | 通过内部 OHEditor |

## 核心抽象| 插件化能力 | 待抽象 | 可提炼来源 | 低 |



### BaseTool 接口### 4.3 合并设计（规划）

```python- 抽象“编辑内核”接口：`load` / `apply_operation(EditOp)` / `persist` / `render_snippet`。

class BaseTool:- 增强插件：`HistoryPlugin`、`LintPlugin`、`PathSecurityPlugin`。

    def get_name(self) -> str: ...- 现有 `oh_editor` 迁移为：内核 + 三插件组合示例；`TextEditorTool` 为“纯内核”默认实现。

    def get_description(self) -> str: ...- 历史 LangChain 版本（已移除）：调用统一适配 API，去除重复逻辑。

    async def execute(self, arguments: dict) -> ToolResult: ...

```### 4.4 `str_replace` 策略建议

- 保持：要求 old_str 唯一；多匹配报错

### ToolResult 结构- 增强：可选 fuzzy/上下文窗口（未来）

```python- 失败模式：提供行号 + 建议（如“请多包含前后 2 行”）

@dataclass

class ToolResult:### 4.5 未来 TODO

    success: bool- [ ] 提炼 `edit_core.py`

    result: Any = None- [ ] 抽离历史 & lint 为独立类

    error: str = None- [ ] 为 JSON / YAML / TOML 实现结构化 diff 模块（复用统一 snippet 输出）

    metadata: dict = None

```---

## 5. JSON 专用编辑工具

## 安全特性`json_edit_tool` 提供结构化操作：

- operation: view | set | add | remove

### Shell安全- JSONPath 支持精确/多匹配；`set` 支持批量更新；`add` 限制目标为对象键或数组索引；`remove` 逆序删除避免索引偏移。

- **命令黑名单**：防止危险命令执行

- **路径验证**：确保文件操作在安全范围内优势 vs 文本编辑：

- **审计日志**：完整的操作记录和监控| 需求 | JSON 专用 | 通用文本编辑 |

|------|-----------|---------------|

### 文件安全| 精确定位 | JSONPath | 依赖 old_str 文本匹配 |

- **绝对路径要求**：所有文件操作使用绝对路径| 防止结构破坏 | 高（解析+再序列化） | 低（可能破坏逗号/括号） |

- **越界检查**：防止访问项目根目录外的文件| 批量操作 | 支持 | 需多次调用 |

- **权限验证**：检查文件操作权限| 学习成本 | 中（语法） | 低 |



## 使用示例保留策略：并存，用于比较“结构化 vs 自由文本”在自动化修改中的成功率。



### 基本工具使用未来增强：

```python- [ ] 支持 append（数组结尾）与 upsert

from fm_agent.tools.edit_tool import EditTool- [ ] 校验 Schema（可选 JSON Schema）

- [ ] 变更预览 diff 模式

editor = EditTool()

result = await editor.execute("replace", {---

    "file_path": "/absolute/path/to/file.py",## 6. Shell / 系统执行工具

    "old_string": "old_code",| 工具 | 模式 | 持久性 | 适用场景 | 风险控制 |

    "new_string": "new_code"|------|------|--------|----------|----------|

})| `bash` | 交互会话 | 是（restart 控制） | 连续构建 / 多步流程 / 保留环境变量 | 需防输出累积 / 超时 |

```| `run_shell_cmd` | 一次性子进程 | 否 | 简单单步命令 / 无状态任务 | 重复启动开销较大 |



### 插件增强并存优势：在调试/清理/潜在会话污染时可快速回退到一次性执行模式。

```python

from fm_agent.tools.plugins import HistoryPlugin, LintPlugin未来增强：

- [ ] 统一超时 / 输出截断策略配置化

editor = EditTool()- [ ] 安全白名单/黑名单（防 rm -rf）

editor.add_plugin(HistoryPlugin())- [ ] 资源统计（耗时/最大内存）

editor.add_plugin(LintPlugin())

---

# 现在编辑操作会自动记录历史和进行代码检查## 7. 代码知识与结构分析工具

```| 工具/模块 | 作用 | 技术基础 | 结果精度 | 适合问题类型 |

|-----------|------|----------|----------|--------------|

### 向量搜索| CKG (`ckg_tool`) | AST图谱构建+查询 | tree-sitter + SQLite | 高（结构一致） | 函数/类关系、交叉引用 |

```python| dev_knowledge / project_knowledge | 语义知识 / 项目级提取 | (未完全展开) 可能 Embeddings / 索引 | 中 | 高层语义问答 |

from fm_agent.tools.vector_tool import VectorTool| python_structure | Python结构抽取 | AST / 解析器 | 中高 | 语言特定结构速览 |

| search | 文本/代码检索 | 倒排索引或简单 grep | 低~中 | 快速定位片段 |

vector_tool = VectorTool()

results = await vector_tool.execute("search", {### 7.1 语义向量检索后端（新增）

    "query": "function to calculate fibonacci",为统一检索与案例复用奠定基础：

    "limit": 5- 抽象接口：`EmbeddingBackend` (`upsert/delete/query/count`)

})- 默认实现：`InMemoryCharNgramBackend`（零依赖，适合 demo）

```- 语义实现：`SentenceTransformerBackend`（延迟加载，支持环境变量 `FM_AGENT_EMBEDDING_MODEL`、批大小 `FM_AGENT_EMBEDDING_BATCH`）

- Hybrid 排序：`final = W_vec * cosine + (1-W_vec) * token_jaccard`，通过 `HYBRID_VECTOR_WEIGHT` 调整，默认 0.7。

## 性能优化- 环境切换：`FM_AGENT_EMBEDDING_BACKEND=ngram|sentence`，语义模型不可用时自动回退 ngram。



### 缓存策略后续：引入外部向量库（Chroma/Milvus）作为持久化后端，支持元数据过滤与批量更新。测试需增加 mock 模型以避免 CI 下载大模型。

- **向量缓存**：相似查询结果缓存

- **文件内容缓存**：频繁访问文件缓存### 7.2 案例推理（Case-Based Reasoning，规划中）

- **编译结果缓存**：AST解析结果缓存目标：历史问题 + 解决步骤案例库（ProblemCase），在新问题到来时：语义检索相似案例 → 合成标准化分步计划。

数据结构草案：`ProblemCase(id, statement, steps[List[ProblemStep]], final_answer, tags, embedding, quality_score)`。

### 并发处理合成算法（MVP）：步骤标题归一化 + 频次统计 + 顺序稳定排序 + detail 合并 + 差异适配。

- **异步执行**：所有工具支持异步操作输出：`QueryItem(kind='plan', extra={'steps': [...], 'derived_from': [...]})`。

- **连接池**：数据库和外部服务连接池后续增强：调用关系辅助（CKG）、步骤聚类、质量评分驱动的裁剪、LLM 语言优化。

- **批处理**：支持批量操作优化

融合计划：

### 资源管理1. 定义统一查询接口：`query(type=..., pattern=..., scope=...)`。

- **内存限制**：大文件处理内存控制2. CKG 提供结构层 + dev_knowledge 提供语义层，组合回答。

- **超时控制**：防止长时间运行的操作3. 结果 Ranking：结构精确命中 > 语义近似 > 纯文本匹配。

- **清理机制**：自动清理临时资源

未来增强：

## 扩展开发- [ ] 构建缓存状态描述（版本哈希）

- [ ] 增量更新（git diff 驱动）

### 添加新工具- [ ] 统一输出 schema （JSON lines 或 typed object）

```python

from fm_agent.tools.base import BaseTool, ToolResult---

## 8. 思考规划与任务控制工具

class MyCustomTool(BaseTool):- `sequential_thinking_tool`: 结构化记录多步推理。输出可转为后续指令计划。

    def get_name(self) -> str:- `task_done_tool`: 明确任务完成信号，终止后续自动调用链。

        return "my_custom_tool"

潜在增强：

    def get_description(self) -> str:- [ ] 在 thinking 结果中嵌入所用工具调用摘要

        return "My custom tool description"- [ ] 失败节点注释（error propagation）



    def get_parameters(self) -> dict:---

        return {## 9. 执行策略（Docker 等）

            "type": "object",`docker_tool_executor.py`：决定调用是否在容器内运行，负责：

            "properties": {- 工具白名单 / 路由

                "input": {"type": "string"}- 路径映射（宿主与容器）

            },- 隔离运行（安全/依赖差异）

            "required": ["input"]

        }未来：

- [ ] 执行策略配置文件（YAML）

    async def execute(self, arguments: dict) -> ToolResult:- [ ] 多后端：Docker / Firecracker / Remote Sandbox

        try:- [ ] 结果缓存（相同输入 hash 命中）

            # 实现工具逻辑

            result = process_input(arguments["input"])---

            return ToolResult(success=True, result=result)## 10. 增强插件（规划）

        except Exception as e:| 插件 | 来源 | 能力 | 挂载点 |

            return ToolResult(success=False, error=str(e))|------|------|------|--------|

```| 历史 (HistoryPlugin) | `edit_history` | 保存最近 N 次内容 | 编辑内核 commit 前 |

| Lint (LintPlugin) | `linter` | 差异质量扫描 | 编辑后出结果前 |

### 添加新插件| 路径安全 (PathSecurityPlugin) | `oh_editor` 逻辑 | 防止越界 | 操作解析阶段 |

```python| Diff 预览 | 计划 | 结构化 diff | 提交前确认 |

from fm_agent.tools.plugins.base import EditPlugin

---

class MyPlugin(EditPlugin):## 11. 重复项与合并/保留策略决议

    async def before_edit(self, operation: str, args: dict) -> dict:| 重复域 | 方案 | 状态 |

        # 编辑前的处理|---------|------|------|

        return args| 编辑功能多实现 | 统一“编辑内核”，保留一个增强示例 | 待实施 |

| Shell 双实现 | 保留双轨（会话 vs 一次性） | 确认 |

    async def after_edit(self, operation: str, result: ToolResult) -> ToolResult:| 目录分布（`tools/` vs `tools/standalone/`） | 已收敛到同一包下，后续持续抽象公共能力以减少分叉 | ✅ |

        # 编辑后的处理| 代码知识多模块 | 统一查询接口 + 分层返回 | 规划中 |

        return result| LangChain 工具（已下线） | 完成迁移，参考历史记录 | ✅ |

```

---

## 测试和验证## 12. 新工具接入规范

最低要求：

### 单元测试- 提供：`get_name()`, `get_description()`, `get_parameters()`, `execute()`。

```bash- 参数：统一使用绝对路径（除非特别声明 root 相对模式），布尔明确命名。

# 运行所有工具测试- 错误：`ToolExecResult(error=..., error_code != 0)`；成功时 `error=None`。

pytest tests/tools/- 输出：避免超长（> 8KB 时截断并标记 `<output clipped>`）。

- 日志：必要上下文（操作、目标路径、截断说明）。

# 测试特定工具

pytest tests/tools/test_edit_tool.py安全基线：

```- 文件写操作需校验路径合法性（在 root 内）。

- 外部进程调用限制（超时 + 输出截断 + 非交互）。

### 集成测试

- **端到端测试**：完整工作流验证---

- **性能测试**：工具执行性能基准## 13. 评测与对比路线（Roadmap）

- **安全测试**：安全边界和权限测试| 维度 | 指标 | 工具组 | 说明 |

|------|------|--------|------|

## 路线图| 编辑正确率 | 成功/失败比例 | 通用 vs JSON 专用 | 随机修改脚本集合 | 

| 时间成本 | 平均修改耗时 | Bash 会话 vs 一次性 | 多步构建链路 | 

### 已完成 ✅| 变更安全 | 破坏语法率 | 有/无 lint 插件 | AST / 编译校验 | 

- [x] 完整的工具生态系统（40+工具）| 知识回答精度 | Top@K 结构命中 | CKG vs dev_knowledge vs search | 标注问答集 | 

- [x] 插件化架构| 案例复用质量 | 计划步骤覆盖率 | CaseProvider vs 无案例 | 合成步骤与人工参考比对 | 

- [x] 安全审计系统

- [x] 多种存储后端阶段：

- [x] 容器化支持1. 收集基准任务集合

2. 自动执行并记录指标

### 进行中 🚧3. 生成对比报告（Markdown + CSV）

- [ ] 工具自动选择（基于任务类型）

- [ ] 性能监控和优化---

- [ ] 更多外部集成## 14. 后续 Roadmap & TODO

短期（S1）

### 计划中 📋- [ ] 抽象编辑内核 + 插件接口初稿

- [ ] 分布式工具执行- [ ] JSON 编辑 append/upsert 支持

- [ ] 工具市场和社区贡献- [ ] Shell 安全策略（命令审计与黑名单）

- [ ] AI辅助工具生成
中期（S2）
- [ ] 统一知识查询接口 (QueryService)
- [ ] CKG 增量构建
- [ ] 执行策略 YAML 配置化

长期（S3）
- [ ] 结构化 diff/patch 审批流
- [ ] 多执行后端（Firecracker）
- [ ] 工具自动选择模型（基于历史成功率）
- [ ] 案例知识库 ProblemCase & CaseProvider 初始实现
- [ ] 语义向量后端与外部持久化（Chroma 集成）
- [ ] Score 归一化与查询指标统计

---
## 附录：占位符 / 待补充
- 编辑内核 UML（TODO）
- 插件接口伪代码（TODO）
- Query 接口 schema（TODO）

> End of v0.1
