"""Project knowledge indexing and search utilities for standalone tools."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from ...embedding import char_ngram_embedding, jaccard_similarity

DEFAULT_PATTERNS: Tuple[str, ...] = (
    "*.py",
    "*.md",
    "*.rst",
    "*.txt",
    "*.java",
    "*.js",
    "*.ts",
    "*.tsx",
)

INDEX_FILENAME = "knowledge_index.json"
INDEX_VERSION = 1
CHUNK_SIZE_DEFAULT = 180
CHUNK_OVERLAP_DEFAULT = 40
EMBED_DIM = 128
PREVIEW_CHARS = 800
MAX_FILE_SIZE_BYTES = 800_000


@dataclass(slots=True)
class FileStat:
    path: Path
    relative_path: str
    mtime: float
    size: int


@dataclass(slots=True)
class FileContent:
    stat: FileStat
    lines: List[str]


@dataclass(slots=True)
class ChunkRecord:
    path: str
    start_line: int
    end_line: int
    content: str
    embedding: List[float]


@dataclass(slots=True)
class SearchResult:
    chunk: ChunkRecord
    score: float


class ProjectKnowledgeIndex:
    """In-memory representation of project knowledge chunks."""

    VERSION = INDEX_VERSION

    def __init__(
        self,
        root: Path,
        cache_dir: Path,
        meta: Dict[str, object],
        manifest: Dict[str, Dict[str, float]],
        chunks: List[ChunkRecord],
    ) -> None:
        self.root = root
        self.cache_dir = cache_dir
        self.meta = meta
        self.manifest = manifest
        self.chunks = chunks

    @property
    def num_files(self) -> int:
        return len(self.manifest)

    @property
    def num_chunks(self) -> int:
        return len(self.chunks)

    @classmethod
    def load(cls, root: Path, cache_dir: Path) -> Optional["ProjectKnowledgeIndex"]:
        index_path = cache_dir / INDEX_FILENAME
        if not index_path.exists():
            return None
        try:
            data = json.loads(index_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):  # pragma: no cover - corrupt cache
            return None
        meta = data.get("meta", {})
        manifest = data.get("manifest", {})
        chunks_data = data.get("chunks", [])
        chunks: List[ChunkRecord] = []
        for entry in chunks_data:
            try:
                embedding = [float(v) for v in entry["embedding"]]
                chunks.append(
                    ChunkRecord(
                        path=entry["path"],
                        start_line=int(entry["start_line"]),
                        end_line=int(entry["end_line"]),
                        content=str(entry["content"]),
                        embedding=embedding,
                    )
                )
            except (KeyError, ValueError, TypeError):  # pragma: no cover - defensive
                continue
        return cls(root=root, cache_dir=cache_dir, meta=meta, manifest=manifest, chunks=chunks)

    @classmethod
    def build(
        cls,
        root: Path,
        cache_dir: Path,
        files: Sequence[FileContent],
        manifest: Dict[str, Dict[str, float]],
        *,
        patterns: Sequence[str],
        chunk_size: int,
        chunk_overlap: int,
        embedding_dim: int,
        max_files: Optional[int],
        max_file_size: int,
        preview_chars: int,
    ) -> "ProjectKnowledgeIndex":
        chunks: List[ChunkRecord] = []
        for file in files:
            lines = file.lines
            if not lines:
                continue
            line_count = len(lines)
            for start, end in _chunk_ranges(line_count, chunk_size, chunk_overlap):
                snippet = "\n".join(lines[start:end]).strip()
                if not snippet:
                    continue
                embedding = char_ngram_embedding(snippet, top_k=embedding_dim)
                if len(snippet) > preview_chars:
                    content = snippet[:preview_chars]
                else:
                    content = snippet
                chunks.append(
                    ChunkRecord(
                        path=file.stat.relative_path,
                        start_line=start + 1,
                        end_line=end,
                        content=content,
                        embedding=embedding,
                    )
                )
        meta: Dict[str, object] = {
            "version": cls.VERSION,
            "patterns": list(patterns),
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "embedding_dim": embedding_dim,
            "max_files": max_files,
            "max_file_size": max_file_size,
            "preview_chars": preview_chars,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "chunk_count": len(chunks),
        }
        return cls(root=root, cache_dir=cache_dir, meta=meta, manifest=manifest, chunks=chunks)

    def save(self) -> None:
        payload = {
            "meta": self.meta,
            "manifest": self.manifest,
            "chunks": [
                {
                    "path": chunk.path,
                    "start_line": chunk.start_line,
                    "end_line": chunk.end_line,
                    "content": chunk.content,
                    "embedding": [round(value, 6) for value in chunk.embedding],
                }
                for chunk in self.chunks
            ],
        }
        index_path = self.cache_dir / INDEX_FILENAME
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def is_compatible(
        self,
        *,
        patterns: Sequence[str],
        chunk_size: int,
        chunk_overlap: int,
        embedding_dim: int,
        max_files: Optional[int],
        max_file_size: int,
    ) -> bool:
        meta = self.meta
        if meta.get("version") != self.VERSION:
            return False
        if sorted(meta.get("patterns", [])) != sorted(patterns):
            return False
        if meta.get("chunk_size") != chunk_size:
            return False
        if meta.get("chunk_overlap") != chunk_overlap:
            return False
        if meta.get("embedding_dim") != embedding_dim:
            return False
        if meta.get("max_files") != max_files:
            return False
        if meta.get("max_file_size") != max_file_size:
            return False
        return True

    def matches_manifest(self, manifest: Dict[str, Dict[str, float]]) -> bool:
        existing_keys = set(self.manifest.keys())
        new_keys = set(manifest.keys())
        if existing_keys != new_keys:
            return False
        for key, info in manifest.items():
            recorded = self.manifest.get(key)
            if recorded is None:
                return False
            if recorded.get("size") != info.get("size"):
                return False
            if abs(float(recorded.get("mtime", 0.0)) - float(info.get("mtime", 0.0))) > 1e-6:
                return False
        return True

    def search(self, query: str, *, top_k: int, min_score: float) -> List[SearchResult]:
        if not query:
            return []
        embedding_dim = int(self.meta.get("embedding_dim", EMBED_DIM))
        query_vec = char_ngram_embedding(query, top_k=embedding_dim)
        results: List[SearchResult] = []
        for chunk in self.chunks:
            score = jaccard_similarity(query_vec, chunk.embedding)
            if score >= min_score:
                results.append(SearchResult(chunk=chunk, score=score))
        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top_k]


def ensure_index(
    root: Path,
    *,
    patterns: Sequence[str] | None = None,
    chunk_size: int = CHUNK_SIZE_DEFAULT,
    chunk_overlap: int = CHUNK_OVERLAP_DEFAULT,
    max_files: Optional[int] = None,
    max_file_size: int = MAX_FILE_SIZE_BYTES,
    force_rebuild: bool = False,
) -> Tuple[ProjectKnowledgeIndex, bool]:
    root = root.resolve()
    include_patterns = tuple(patterns or DEFAULT_PATTERNS)
    cache_dir = root / ".fm_agent_cache" / "project_knowledge"
    cache_dir.mkdir(parents=True, exist_ok=True)

    file_stats = _collect_file_stats(
        root,
        include_patterns,
        max_files=max_files,
        max_file_size=max_file_size,
    )
    manifest = {
        stat.relative_path: {"mtime": stat.mtime, "size": stat.size}
        for stat in file_stats
    }

    index: Optional[ProjectKnowledgeIndex]
    if not force_rebuild:
        index = ProjectKnowledgeIndex.load(root, cache_dir)
        if index and index.is_compatible(
            patterns=include_patterns,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            embedding_dim=EMBED_DIM,
            max_files=max_files,
            max_file_size=max_file_size,
        ) and index.matches_manifest(manifest):
            return index, False
    else:
        index = None

    file_contents = _load_file_contents(file_stats)
    if not file_contents:
        manifest = {}

    manifest = {
        content.stat.relative_path: {"mtime": content.stat.mtime, "size": content.stat.size}
        for content in file_contents
    }

    index = ProjectKnowledgeIndex.build(
        root,
        cache_dir,
        file_contents,
        manifest,
        patterns=include_patterns,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        embedding_dim=EMBED_DIM,
        max_files=max_files,
        max_file_size=max_file_size,
        preview_chars=PREVIEW_CHARS,
    )
    index.save()
    return index, True


def _collect_file_stats(
    root: Path,
    patterns: Sequence[str],
    *,
    max_files: Optional[int],
    max_file_size: int,
) -> List[FileStat]:
    seen: set[Path] = set()
    stats: List[FileStat] = []
    for pattern in patterns:
        for path in root.rglob(pattern):
            if not path.is_file():
                continue
            try:
                relative = path.relative_to(root)
            except ValueError:
                continue
            if _is_hidden(relative):
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            try:
                file_stat = path.stat()
            except OSError:
                continue
            if file_stat.st_size > max_file_size:
                continue
            if not _looks_text(path):
                continue
            stats.append(
                FileStat(
                    path=resolved,
                    relative_path=str(relative),
                    mtime=file_stat.st_mtime,
                    size=file_stat.st_size,
                )
            )
            if max_files is not None and len(stats) >= max_files:
                return sorted(stats, key=lambda item: item.relative_path)
    return sorted(stats, key=lambda item: item.relative_path)


def _load_file_contents(file_stats: Iterable[FileStat]) -> List[FileContent]:
    contents: List[FileContent] = []
    for stat in file_stats:
        try:
            text = stat.path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        lines = text.splitlines()
        contents.append(FileContent(stat=stat, lines=lines))
    return contents


def _chunk_ranges(line_count: int, chunk_size: int, chunk_overlap: int) -> Iterable[Tuple[int, int]]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap must be >= 0")
    start = 0
    while start < line_count:
        end = min(line_count, start + chunk_size)
        yield start, end
        if end >= line_count:
            break
        start = max(0, end - chunk_overlap)
        if start >= line_count:
            break


def _is_hidden(relative: Path) -> bool:
    return any(part.startswith(".") for part in relative.parts)


def _looks_text(path: Path, block_size: int = 1024) -> bool:
    try:
        with path.open("rb") as handle:
            chunk = handle.read(block_size)
        if not chunk:
            return True
        return b"\0" not in chunk
    except OSError:
        return False


__all__ = [
    "DEFAULT_PATTERNS",
    "ProjectKnowledgeIndex",
    "ensure_index",
    "CHUNK_SIZE_DEFAULT",
    "CHUNK_OVERLAP_DEFAULT",
    "MAX_FILE_SIZE_BYTES",
]
