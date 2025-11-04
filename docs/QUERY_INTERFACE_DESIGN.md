# Unified Query Interface Design (Prototype v0.1)

## 1. 背景与目标
当前代码知识与检索能力分散在多类工具：
- 结构化：`ckg_tool`（AST Graph 查询函数/类/方法）
- 语义知识：`dev_knowledge_fetch`（历史相似 issue 提炼的知识与指导）
- 关键词/正则检索：`search_files_by_keywords`（文件名与内容匹配）

问题：
- 调用入口多，返回结构不统一：文本片段 / 符号位置 / 指导提示混杂。
- Agent 编排层需要编写条件逻辑来决定调用哪个工具。
- 难以在同一次查询中聚合多源结果并做排序或去重。

目标：
1. 提供单一 `QueryService` 供 Agent 调用。
2. 结构化请求 (`QueryRequest`) 与结果 (`QueryResult`/`QueryItem`)。
3. 支持多 Provider（CKG / DevKnowledge / TextSearch）并行聚合。
4. 为未来混合评分与去重奠定基础（Hybrid Ranking）。

## 2. 统一请求与结果模型
### 2.1 QueryRequest
字段：
- `query_type: QueryType` —— 枚举：`code_symbol` / `code_semantic` / `text_search`
- `query: str` —— 符号名、关键词、或语义实例标识（暂用 instance_id）
- `path: Optional[str]` —— 代码根目录（符号查询/文本检索）。
- `symbol_kind: Optional[SymbolKind]` —— 针对符号查询时的类型：`function` / `class` / `class_method`
- `top_k: int` —— 限制每 Provider 返回数量。
- `print_body: bool` —— 符号查询是否返回函数/类体。
- `filters: Dict[str, Any]` —— 灵活附加参数（例如 role、guiding_questions）。
- `allow_generate: bool` —— dev_knowledge 是否允许缺失时生成。

### 2.2 QueryItem
字段：
- `provider: str` —— 数据来源：`ckg` / `dev_knowledge` / `search`
- `kind: str` —— 结果类型：`function` / `class` / `class_method` / `semantic` / `search_hit` / `error`
- `identifier: str` —— 符号名或关键词或 issue id。
- `score: Optional[float]` —— 相关性评分（如果 Provider 提供）。
- `file_path/start_line/end_line` —— 对代码定位的结构化标注。
- `snippet` —— 内容片段（函数体、知识文本、上下文线）。
- `extra: Dict[str, Any]` —— 扩展字段（repo、guiding_questions、知识来源等）。

### 2.3 QueryResult
字段：
- `request: QueryRequest`
- `items: List[QueryItem]`
- `truncated: bool` —— 是否因数量限制被截断。
- `warnings: List[str]` —— Provider 不可用 / 请求缺失字段提示。

## 3. Provider 设计
每个 Provider 满足：
- `supports(request) -> bool` —— 判定是否适用当前请求。
- `execute(request) -> Sequence[QueryItem]` —— 返回结构化结果。

现有适配：
1. `CKGProvider` —— 调用 `CKGTool` 内对应命令；解析纯文本输出生成 `QueryItem`。
2. `DevKnowledgeProvider` —— 调用 `dev_knowledge_fetch`；将知识摘要作为 `semantic` 类型结果。
3. `TextSearchProvider` —— 调用 `search_files_by_keywords`；包装文件命中或行号。

## 4. 聚合流程
伪代码：
```
providers = [CKGProvider(), DevKnowledgeProvider(), TextSearchProvider()]
req = QueryRequest(...)
supported = [p for p in providers if p.supports(req)]
items = []
for p in supported:
    try:
        items += p.execute(req)
    except Exception as e:
        items.append(error_item)
truncate_if_needed(items)
return QueryResult(request=req, items=items)
```

## 5. 与 `store.py` 融合思路
`store.py` 当前维护 Candidate（含 score / metadata）。可以通过 Mixin 增加：
- `unified_query_symbols(...)` —— 写入候选（将符号信息作为 Candidate.metadata）。
- `unified_dev_knowledge(...)` —— 将生成的知识存为 Candidate，score = relevance_score。
- `unified_search_text(...)` —— 把匹配行位置作为 Candidate 对象用于后续引用。

扩展：
- 通过 `Candidate.metadata['query_source'] = provider` 记录来源。
- 引入 `Candidate.score` 回填 QueryItem.score —— 支持后续 top-k 计算。

## 6. 排序与混合评分（后续）
第一版不做跨 Provider 排序，仅聚合。后续策略：
1. 归一化评分（如 dev_knowledge relevance / search 位置惩罚 / CKG 精确匹配权重）。
2. 加权融合：`final_score = w1*symbol_exact + w2*semantic_score + w3*text_hit_density`。
3. 去重：同一 `file_path:start_line` 的多来源合并（保留最高 score + 合并 extra）。

## 7. 错误与边界处理
- 无 Provider 支持：返回 `warnings=['No providers for query_type=...']`。
- 单 Provider 抛异常：生成 `kind=error` 的 QueryItem 收集异常字符串，不中断其它 Provider。
- 超量结果截断：设置统一 MAX_ITEMS（当前 256）并标记 `truncated=True`。

## 8. 安全与性能考量
- 惰性导入：降低基础加载成本。
- 控制外部搜索结果数量：`top_k` + ripgrep 自带限制。
- 避免在同一查询中重复构建 CKG 数据库（后续缓存注入）。
- 生成 dev knowledge 可能触发重型调用：需显式 `allow_generate=True`。

## 9. 扩展点
| 方向 | 说明 | 初始实现 | 后续 | 
|------|------|----------|------|
| 缓存 | CKG 数据库、搜索结果缓存 | 简单内存 | 引入持久层 (sqlite) |
| 排序 | Provider 内部排序 | 依赖原始工具 | 融合加权 |
| 分页 | 无 | - | 支持 offset/limit |
| DSL | 仅枚举字段 | - | 统一 Query DSL（支持 AND/OR） |
| Streaming | 不支持 | - | 分段返回 / 早期结果 | 

## 10. 示例
```
from fm_agent.query_interface import unified_query, QueryType, SymbolKind

# 查询类定义并返回类体
res = unified_query("InMemoryCandidateStore", query_type=QueryType.CODE_SYMBOL, path="./src/fm_agent", symbol_kind=SymbolKind.CLASS, print_body=True)
for item in res.items:
    print(item.file_path, item.start_line, item.end_line)

# 查询历史知识（假设 instance_id = 'repo-1234-45'）
res2 = unified_query("repo-1234-45", query_type=QueryType.CODE_SEMANTIC, filters={"role": "decoder"})
print(res2.items[0].snippet[:500])

# 关键词检索
res3 = unified_query("QueryService", query_type=QueryType.TEXT_SEARCH, path="./src/fm_agent")
for hit in res3.items:
    print(hit.file_path, hit.start_line)
```

## 11. 已实现与 TODO
- [x] 原型代码：`src/fm_agent/query_interface.py`
- [x] 三 Provider 适配
- [x] Mixin Stub
- [ ] CKG 复用现有数据库实例（避免重复构建）
- [ ] 更强解析 CKG 输出（结构化返回 methods/fields）
- [ ] DevKnowledge 多 issue 聚合（top_n > 1）
- [ ] 统一评分基线与排序策略
- [ ] 缓存层 / 异步接口支持

## 12. 与工具大全文档的关联
本设计是 `TOOLS_CATALOG.md` 第 13 节“统一查询接口” 的落地原型，后续更新该目录文档时可用本文件替换占位符并链接。

## 13. 后续演进路线 (v0.2/v0.3)
| 版本 | 重点 | 说明 |
|------|------|------|
| v0.2 | 输出结构强化 | CKG 解析结构体 schema + dev_knowledge 多 issue | 
| v0.3 | 排序融合 | 混合评分 + 去重 + 缓存 | 
| v0.4 | DSL & Streaming | Query DSL & 流式结果聚合 | 

---
**End of Prototype v0.1**
