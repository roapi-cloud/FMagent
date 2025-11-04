"""Standalone development knowledge retrieval tools.

These tools adapt the historical dev knowledge workflow from the legacy LangChain
stack so it can run within the lightweight standalone tooling runtime. The
implementation keeps dependencies optional (Anthropic client, SWE-ReX runtime)
so the tools can still provide cache inspection and dataset introspection even
when heavy services are unavailable.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional

try:  # Optional dependency for dataset loading
    import pandas as pd  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    pd = None  # type: ignore

if TYPE_CHECKING:  # pragma: no cover - typing only
    import pandas as _pd

    DataFrame = _pd.DataFrame
else:  # pragma: no cover - runtime fallback
    DataFrame = Any

try:  # Optional dependency for XML pretty printing
    from lxml import etree  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    etree = None  # type: ignore

ChatAnthropic = None  # legacy placeholder retained for backwards compatibility
create_react_agent = None  # legacy placeholder retained for backwards compatibility
search_files_by_keywords = None  # legacy placeholder retained for backwards compatibility
view_directory = None  # legacy placeholder retained for backwards compatibility
view_file_content = None  # legacy placeholder retained for backwards compatibility
swe_runtime_config = None  # legacy placeholder retained for backwards compatibility
HumanMessage = None  # legacy placeholder retained for backwards compatibility
SystemMessage = None  # legacy placeholder retained for backwards compatibility

from ...prompt.dev_knowledge_prompts import GUIDING_QUESTIONS_PROMPT  # type: ignore
from .registry import ToolContext, ToolResult, register_tool

LOGGER = logging.getLogger(__name__)

DEFAULT_DATASET_PATH = Path(
    "dev_knowl/data/20250707-SwebenchCustom-WithHistoricIssue-Reranking-Summary-Filtered.jsonl"
)
CACHE_ROOT = Path(".fm_agent_cache/dev_knowledge")
HISTORY_CACHE_DIRNAME = "history"
SUMMARY_CACHE_DIRNAME = "summaries"

_GUIDING_PREFIX = "Make sure you tried to answer the following questions:\n"


@dataclass(slots=True)
class RetrievedIssue:
    repo: str
    issue_id: str
    description: str
    patch: str
    patch_commit: str
    relevance_score: Optional[float]
    reranked_position: Optional[int]

    @property
    def cache_key(self) -> str:
        repo_key = self.repo.replace("/", "+")
        return f"{repo_key}_{self.issue_id}"  # consistent with legacy naming


@dataclass(slots=True)
class DevKnowledgePayload:
    dev_knowledge: str
    guiding_questions: str
    source_issue: Dict[str, Any]
    knowledge_source: str
    cache_paths: Dict[str, str]

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        score = payload["source_issue"].get("relevance_score")
        if isinstance(score, (int, float)):
            payload["source_issue"]["relevance_score"] = round(score, 4)
        return payload


def _ensure_directory(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def _resolve_path(root: Path, raw: Optional[str], default: Path) -> Path:
    if raw:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = (root / candidate).resolve()
        return candidate
    return (root / default).resolve()


def _load_dataset(path: Path) -> DataFrame:
    if pd is None:  # pragma: no cover - optional dependency guard
        raise RuntimeError("pandas is required to load dev knowledge datasets")
    if not path.exists():
        raise FileNotFoundError(
            f"Dev knowledge dataset not found at '{path}'. Provide --params dataset or set FM_AGENT_DEV_KNOWLEDGE_DATASET."
        )
    LOGGER.debug("Loading dev knowledge dataset from %s", path)
    frame = pd.read_json(path, lines=True)  # type: ignore[attr-defined]
    if "instance_id" not in frame.columns:
        raise ValueError("Dataset is missing required column 'instance_id'")
    return frame


def _issue_number_from_instance(instance_id: str) -> Optional[int]:
    try:
        return int(instance_id.split("-")[-1])
    except (ValueError, IndexError):  # pragma: no cover - defensive
        return None


_REQUIRED_ISSUE_COLUMNS = (
    "repo",
    "retrieved_issue_number",
    "retrieved_issue_desc",
    "retrieved_patch",
    "retrieved_commit_id",
)


def _normalize_issue_row(row) -> RetrievedIssue:
    missing = [col for col in _REQUIRED_ISSUE_COLUMNS if col not in row or pd.isna(row[col])]  # type: ignore
    if missing:
        raise KeyError(f"Row is missing required columns: {missing}")
    return RetrievedIssue(
        repo=str(row["repo"]),
        issue_id=str(row["retrieved_issue_number"]),
        description=str(row["retrieved_issue_desc"]),
        patch=str(row["retrieved_patch"]),
        patch_commit=str(row["retrieved_commit_id"]),
        relevance_score=float(row["relevance_score"]) if "relevance_score" in row and not pd.isna(row["relevance_score"]) else None,  # type: ignore
        reranked_position=int(row["reranked_position"]) if "reranked_position" in row and not pd.isna(row["reranked_position"]) else None,  # type: ignore
    )


def _format_xml_content(tag: str, content: str) -> str:
    if not content:
        return ""
    if not content.strip().startswith("<"):
        content = (
            content.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
    content = content.strip()
    return f"<{tag}>\n{content}\n</{tag}>\n"


def _extract_xml_content(text: str, tag: str) -> Optional[str]:
    match = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


_DECODER_TAGS = [
    "general_root_cause_analysis_steps",
    "bug_categorization",
    "relevant_architecture",
    "involved_components",
    "specific_involved_classes_functions_methods",
    "feature_or_functionality_of_issue",
    "additional_concepts",
]
_MAPPER_TAGS = [
    "general_fix_pattern",
    "summary_of_fix_checklist",
    "design_patterns_and_coding_practices",
    "additional_concepts",
]
_SOLVER_TAGS = [
    "design_patterns_and_coding_practices",
]


def _tags_for_role(role: str) -> Iterable[str]:
    lowered = role.lower()
    if "decoder" in lowered:
        return _DECODER_TAGS
    if "mapper" in lowered:
        return _MAPPER_TAGS
    if "solver" in lowered:
        return _SOLVER_TAGS
    raise ValueError(f"Unsupported role '{role}'. Expected decoder, mapper, or solver.")


_DECODER_PROMPT = """
You have privileged access to the following project level development knowledge:    
<dev_knowledge>{knowledge_content}</dev_knowledge>
Above developement knowledge are extracted from the history issues that are similar to the current issue.

How to use it:
1. You should first perform the READING and EXPLORATION phases of the current issue.
2. Then, consult these sections and make sure you have covered all the aspects in the knowledge. 
    2.1 If you have not covered the <general_root_cause_analysis_steps> section, you should continue to explore the repository if necessary.
    2.2 If you have not considered the <involved_components> or <relevant_architecture> section, you should reconsider if the current issue is related to the components/architecture in the knowledge and continue to explore the repository if necessary.
3. Consider other sections in the knowledge when you perform the issue analysis.
""".strip()

_MAPPER_PROMPT = """
You have privileged access to the following project level development knowledge:    
<dev_knowledge>{knowledge_content}</dev_knowledge>
Above developement knowledge are extracted from the history issues that are similar to the current issue.

How to use it:
1. When you perform the FIX ANALYSIS phase, you should consider the <general_fix_pattern> and <design_patterns_and_coding_practices> section.
2. After you have generated the fix solution, make sure the <summary_of_fix_checklist> section is covered.
3. Consider the <additional_concepts> section knowledge if applicable.
""".strip()

_SOLVER_PROMPT = """
You have privileged access to the following project level development knowledge:    
<dev_knowledge>{knowledge_content}</dev_knowledge>
Above developement knowledge are extracted from the history issues that are similar to the current issue.
When you edit the code, you should consider the <design_patterns_and_coding_practices> section.
""".strip()


def _construct_prompt(knowledge_content: str, role: str, version: int) -> str:
    if version <= 1:
        return (
            "Consider the steps and hints in the following knowledge wrap in <dev_knowledge> tag provided by a human expert in solving a similar history issue. You should adapt the steps and hints to the current issue.\n"
            + "<dev_knowledge>"
            + knowledge_content
            + "</dev_knowledge>\n"
        )
    lowered = role.lower()
    if "decoder" in lowered:
        return _DECODER_PROMPT.format(knowledge_content=knowledge_content)
    if "mapper" in lowered:
        return _MAPPER_PROMPT.format(knowledge_content=knowledge_content)
    if "solver" in lowered:
        return _SOLVER_PROMPT.format(knowledge_content=knowledge_content)
    raise ValueError(f"Unsupported role '{role}'. Expected decoder, mapper, or solver.")


def _format_role_knowledge(raw_knowledge: str, role: str) -> str:
    tags = _tags_for_role(role)
    collected = []
    for tag in tags:
        snippet = _extract_xml_content(raw_knowledge, tag)
        if snippet:
            collected.append(_format_xml_content(tag, snippet))
    return "\n".join(collected).strip()


def _pretty_xml(text: str) -> str:
    if not text or etree is None:  # pragma: no cover - optional dependency
        return text
    parser = etree.XMLParser(remove_blank_text=True)
    try:
        root = etree.fromstring(text.encode("utf-8"), parser)
        return etree.tostring(root, pretty_print=True, encoding="unicode")
    except Exception:  # pragma: no cover - best effort formatting
        return text


_GENERATION_UNAVAILABLE_MESSAGE = (
    "Dev knowledge generation requires the legacy LangChain/SWE-ReX stack, "
    "which has been removed from the standalone tool runtime. Pre-populate "
    "the cache or provide offline summaries instead."
)


class DevKnowledgeManager:
    def __init__(self, root: Path, *, dataset_path: Optional[str] = None, cache_dir: Optional[str] = None) -> None:
        env_dataset = os.environ.get("FM_AGENT_DEV_KNOWLEDGE_DATASET")
        resolved_dataset = dataset_path or env_dataset
        self.root = root
        self.dataset_path = _resolve_path(root, resolved_dataset, DEFAULT_DATASET_PATH) if resolved_dataset or DEFAULT_DATASET_PATH else None
        self.cache_root = _ensure_directory(_resolve_path(root, cache_dir, CACHE_ROOT))
        self.history_cache_dir = _ensure_directory(self.cache_root / HISTORY_CACHE_DIRNAME)
        self.summary_cache_dir = _ensure_directory(self.cache_root / SUMMARY_CACHE_DIRNAME)

    def load_dataset(self) -> DataFrame:
        return _load_dataset(self.dataset_path)

    def select_issues(
        self,
        frame: DataFrame,
        instance_id: str,
        *,
        top_n: int,
        exclude_future: bool = True,
        score_cap: Optional[float] = None,
    ) -> List[RetrievedIssue]:
        subset = frame[frame["instance_id"] == instance_id]
        if subset.empty:
            return []
        issue_number = _issue_number_from_instance(instance_id)
        if exclude_future and issue_number is not None and "retrieved_issue_number" in subset.columns:
            subset = subset[subset["retrieved_issue_number"] < issue_number]
        if score_cap is not None and "relevance_score" in subset.columns:
            subset = subset[subset["relevance_score"] <= score_cap]
        if subset.empty:
            return []
        if "reranked_position" in subset.columns:
            subset = subset.sort_values(by="reranked_position")
        elif "relevance_score" in subset.columns:
            subset = subset.sort_values(by="relevance_score", ascending=False)
        issues: List[RetrievedIssue] = []
        for _, row in subset.head(top_n).iterrows():
            try:
                issues.append(_normalize_issue_row(row))
            except KeyError as exc:
                LOGGER.warning("Skipping malformed retrieved issue row: %s", exc)
        return issues

    def _analysis_path(self, issue: RetrievedIssue) -> Path:
        return self.history_cache_dir / f"{issue.cache_key}_step_analysis.txt"

    def _summary_path(self, issue: RetrievedIssue) -> Path:
        return self.history_cache_dir / f"{issue.cache_key}_step_summary.txt"

    def load_or_generate_knowledge(
        self,
        issue: RetrievedIssue,
        *,
        instance_id: str,
        allow_generate: bool,
    ) -> Dict[str, Any]:
        analysis_path = self._analysis_path(issue)
        summary_path = self._summary_path(issue)
        summary_text = summary_path.read_text(encoding="utf-8") if summary_path.exists() else None
        analysis_text = analysis_path.read_text(encoding="utf-8") if analysis_path.exists() else None
        cache_hit = summary_text is not None
        if summary_text:
            LOGGER.info("Loaded cached dev knowledge summary for %s", issue.cache_key)
        if summary_text is None and not allow_generate:
            raise RuntimeError(
                "No cached dev knowledge summary was found. Pre-populate the cache under "
                "'.fm_agent_cache/dev_knowledge/history/' or provide a dataset with summaries."
            )
        if (summary_text is None or analysis_text is None) and allow_generate:
            LOGGER.warning(
                "Dev knowledge generation requested for %s but LangChain-based backend has been removed.",
                issue.cache_key,
            )
            raise RuntimeError(_GENERATION_UNAVAILABLE_MESSAGE)
        if not summary_text:
            raise RuntimeError("Failed to obtain dev knowledge summary for issue")
        return {
            "analysis": analysis_text,
            "summary": summary_text,
            "cache_hit": cache_hit,
            "analysis_path": str(analysis_path.relative_to(self.root)),
            "summary_path": str(summary_path.relative_to(self.root)),
        }


def _generate_guiding_questions(issue_description: str, knowledge: str) -> str:
    if not issue_description:
        return ""
    if not _extract_xml_content(knowledge, "general_root_cause_analysis_steps"):
        return ""
    LOGGER.warning("Guiding question generation skipped: %s", _GENERATION_UNAVAILABLE_MESSAGE)
    return ""


def _parse_positive_int(value: Any, *, name: str, default: int, minimum: int = 1) -> int:
    if value is None:
        return default
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be an integer")
    if result < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return result


def _parse_bool(value: Any, *, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes", "y"}:
            return True
        if lowered in {"false", "0", "no", "n"}:
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def _parse_float(value: Any, *, name: str, default: Optional[float]) -> Optional[float]:
    if value is None:
        return default
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number")
    return result


def _build_payload(
    *,
    knowledge_text: str,
    role: str,
    prompt_version: int,
    guiding_questions: str,
    issue: RetrievedIssue,
    cache_info: Dict[str, Any],
) -> DevKnowledgePayload:
    role_specific = _format_role_knowledge(knowledge_text, role)
    prompt_text = _construct_prompt(role_specific or knowledge_text, role, prompt_version)
    pretty_prompt = _pretty_xml(prompt_text) if prompt_version <= 1 else prompt_text
    return DevKnowledgePayload(
        dev_knowledge=pretty_prompt,
        guiding_questions=guiding_questions,
        source_issue={
            "repo": issue.repo,
            "issue_id": issue.issue_id,
            "relevance_score": issue.relevance_score,
            "reranked_position": issue.reranked_position,
        },
        knowledge_source="generated" if not cache_info.get("cache_hit", True) else "cache",
        cache_paths={
            "analysis": cache_info.get("analysis_path", ""),
            "summary": cache_info.get("summary_path", ""),
        },
    )


@register_tool("dev_knowledge_fetch")
def dev_knowledge_fetch(context: ToolContext, params: Dict[str, Any]) -> ToolResult:
    instance_id = params.get("instance_id")
    role = params.get("role", "decoder")
    issue_description = params.get("issue_description", "")
    if not isinstance(instance_id, str) or not instance_id.strip():
        return ToolResult(ok=False, error="instance_id must be a non-empty string")
    if not isinstance(role, str) or not role.strip():
        return ToolResult(ok=False, error="role must be a non-empty string")
    try:
        top_n = _parse_positive_int(params.get("top_n"), name="top_n", default=1, minimum=1)
        prompt_version = _parse_positive_int(params.get("prompt_version"), name="prompt_version", default=2, minimum=1)
        exclude_future = _parse_bool(params.get("exclude_future"), default=True)
        allow_generate = _parse_bool(params.get("allow_generate"), default=False)
        score_cap = _parse_float(params.get("score_cap"), name="score_cap", default=None)
        want_guiding = _parse_bool(params.get("guiding_questions"), default=False)
    except ValueError as exc:
        return ToolResult(ok=False, error=str(exc))

    manager = DevKnowledgeManager(
        context.root_path,
        dataset_path=params.get("dataset"),
        cache_dir=params.get("cache_dir"),
    )

    try:
        frame = manager.load_dataset()
    except Exception as exc:
        return ToolResult(ok=False, error=str(exc))

    issues = manager.select_issues(
        frame,
        instance_id,
        top_n=top_n,
        exclude_future=exclude_future,
        score_cap=score_cap,
    )
    if not issues:
        return ToolResult(
            ok=True,
            output={
                "dev_knowledge": "",
                "guiding_questions": "",
                "knowledge_source": "not_found",
                "source_issue": None,
                "cache_paths": {},
                "message": f"No historical issues found for instance_id {instance_id}",
            },
        )

    primary_issue = issues[0]
    try:
        cache_info = manager.load_or_generate_knowledge(
            primary_issue,
            instance_id=instance_id,
            allow_generate=allow_generate,
        )
    except Exception as exc:
        return ToolResult(ok=False, error=str(exc))

    knowledge_text = cache_info.get("summary", "")
    if not knowledge_text:
        return ToolResult(ok=False, error="Dev knowledge summary was empty after retrieval")

    guiding = ""
    if want_guiding:
        try:
            guiding = _generate_guiding_questions(issue_description, knowledge_text)
        except Exception as exc:  # pragma: no cover - best effort
            LOGGER.warning("Failed to generate guiding questions: %s", exc)
            guiding = ""

    payload = _build_payload(
        knowledge_text=knowledge_text,
        role=role,
        prompt_version=prompt_version,
        guiding_questions=guiding,
        issue=primary_issue,
        cache_info=cache_info,
    )

    extra_issues = []
    if top_n > 1 and len(issues) > 1:
        for extra in issues[1:]:
            extra_issues.append({
                "repo": extra.repo,
                "issue_id": extra.issue_id,
                "relevance_score": extra.relevance_score,
                "reranked_position": extra.reranked_position,
            })

    output = payload.to_dict()
    if extra_issues:
        output["alternatives"] = extra_issues
    output["instance_id"] = instance_id
    output["prompt_version"] = prompt_version
    return ToolResult(ok=True, output=output)


@register_tool("dev_knowledge_list")
def dev_knowledge_list(context: ToolContext, params: Dict[str, Any]) -> ToolResult:
    instance_id = params.get("instance_id")
    if not isinstance(instance_id, str) or not instance_id.strip():
        return ToolResult(ok=False, error="instance_id must be a non-empty string")
    try:
        top_n = _parse_positive_int(params.get("top_n"), name="top_n", default=3, minimum=1)
        exclude_future = _parse_bool(params.get("exclude_future"), default=True)
        score_cap = _parse_float(params.get("score_cap"), name="score_cap", default=None)
    except ValueError as exc:
        return ToolResult(ok=False, error=str(exc))

    manager = DevKnowledgeManager(
        context.root_path,
        dataset_path=params.get("dataset"),
        cache_dir=params.get("cache_dir"),
    )
    try:
        frame = manager.load_dataset()
    except Exception as exc:
        return ToolResult(ok=False, error=str(exc))

    issues = manager.select_issues(
        frame,
        instance_id,
        top_n=top_n,
        exclude_future=exclude_future,
        score_cap=score_cap,
    )
    data = [
        {
            "repo": issue.repo,
            "issue_id": issue.issue_id,
            "relevance_score": issue.relevance_score,
            "reranked_position": issue.reranked_position,
        }
        for issue in issues
    ]
    return ToolResult(
        ok=True,
        output={
            "instance_id": instance_id,
            "candidates": data,
            "dataset": str(manager.dataset_path),
        },
    )
