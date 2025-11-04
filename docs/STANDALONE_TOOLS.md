# FM Agent Tools: Standalone Submodule

这个子模块提供了一个轻量级的工具运行时，**不**依赖于
LangChain。工具可以直接从命令行执行，并在稍后由 FM Agent 编排器组合使用。它是统一 `fm_agent.tools` 包的一部分。

## 运行 CLI

仓库使用 `src/` 布局，因此在调用运行器时记得将其添加到 `PYTHONPATH`。

```bash
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool view_directory --params '{"path": "."}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool run_shell_cmd --params '{"command": "ls", "timeout": 30}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool view_file_content --params '{"path": "README.md", "start_line": 1, "end_line": 40}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool search_files_by_keywords --params '{"keywords": ["TODO", "register_tool"], "max_results": 5}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool view_python_structure --params '{"path": "src/fm_agent/tools/standalone/registry.py"}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool git_diff --params '{"staged": false, "max_chars": 2000}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool oh_editor --params '{"command": "view", "path": "docs/STANDALONE_TOOLS.md", "view_range": [1, 40]}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool build_project_knowledge --params '{"patterns": ["*.py", "*.md"], "max_files": 200}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool search_project_knowledge --params '{"query": "ToolResult dataclass", "top_k": 5}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool dev_knowledge_fetch --params '{"instance_id": "django__django-11333", "role": "decoder", "guiding_questions": true}'
PYTHONPATH=src python -m fm_agent.tools.standalone.runner --tool dev_knowledge_list --params '{"instance_id": "django__django-11333", "top_n": 5}'
```

> ℹ️ 搜索工具优先使用 [`ripgrep`](https://github.com/BurntSushi/ripgrep)（如果可用），
> 如果 `rg` 缺失则回退到纯 Python 扫描。

> 💡 `git_diff` 将原始 diff 写入 stdout；提供 `"output_path"` 参数以在项目根目录下持久化以供稍后审查。

> 🛠️ `oh_editor` 镜像 OpenHands 编辑命令（`view`、`create`、`str_replace`、`insert`），并在 `enable_linting` 为 true 或目标文件为 `.py` 时自动运行 Python 编辑的 lint 检查。
> Linting 优先使用 `flake8` 和可选的 Tree-Sitter 语法，如果这些二进制文件缺失，则优雅地回退到仅语法检查。

> 📚 知识工具将索引存储在相对于所选根目录的 `.fm_agent_cache/project_knowledge/` 下。在大型重构后重新运行 `build_project_knowledge` 并设置 `force_rebuild=true` 以刷新缓存的嵌入。

> 🧠 `dev_knowledge_fetch` 检查历史问题数据集（默认为 `dev_knowl/data/...jsonl`），并从 `.fm_agent_cache/dev_knowledge/history/` 加载缓存的 SWE-ReX 分析。设置 `allow_generate=true` 以在 Anthropic 和 SWE-ReX 依赖可用时触发实时分析。使用 `dev_knowledge_list` 在不读取缓存的情况下检查排名历史候选。

- `--tool` — 要执行的注册工具名称。
- `--root` — 可选项目根目录（默认为当前工作目录）。
- `--params` — 工具特定参数的 JSON 字符串。上面的示例显示了目录列表、shell 命令执行和行范围查看。

运行器打印包含 `ok`、`output` 和 `error` 字段的 JSON 负载。
退出代码在成功时为 `0`，在工具失败时为 `1`。

## 添加新工具

1. 实现一个接收 `(context: ToolContext, params: dict)` 并返回 `ToolResult` 的函数。请参见 `tools/standalone/shell.py` 和 `tools/standalone/file_view.py` 的示例。
2. 在 `fm_agent.tools.standalone` 中使用 `@register_tool("your_tool_name")` 装饰函数。
3. 从 `fm_agent.tools.standalone.__init__` 导入模块，以便在导入包时发生注册。

工具可以保持可选，直到编排器需要它们。独立运行器提供了一种在将其连接到系统的其余部分之前快速验证功能的方法。
