"""Disk-backed history manager for file edits."""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

try:
    from diskcache import Cache  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    Cache = None  # type: ignore[assignment]


class FileHistoryManager:
    """Manages a bounded edit history for files using a disk cache."""

    def __init__(
        self,
        max_history_per_file: int = 5,
        history_dir: Optional[Path] = None,
    ) -> None:
        self.max_history_per_file = max_history_per_file
        if Cache is None:
            self.cache = _InMemoryCache(max_history_per_file)
            return

        if history_dir is None:
            history_dir = Path(tempfile.mkdtemp(prefix="oh_editor_history_"))
        self.cache = Cache(str(history_dir), size_limit=5e8)  # 500MB

    def add_history(self, file_path: Path, content: str) -> None:
        key = str(file_path)
        entries_key = f"{key}:entries"
        counter_key = f"{key}:counter"
        entries = self.cache.get(entries_key, [])
        counter = self.cache.get(counter_key, 0)

        entry_key = f"{key}:{counter}"
        self.cache.set(entry_key, content)
        entries.append(entry_key)
        counter += 1

        if len(entries) > self.max_history_per_file:
            old_key = entries.pop(0)
            self.cache.delete(old_key)

        self.cache.set(entries_key, entries)
        self.cache.set(counter_key, counter)

    def get_last_history(self, file_path: Path) -> Optional[str]:
        key = str(file_path)
        entries_key = f"{key}:entries"
        entries = self.cache.get(entries_key, [])

        if not entries:
            return None

        last_key = entries.pop()
        content = self.cache.get(last_key)
        self.cache.delete(last_key)
        self.cache.set(entries_key, entries)
        return content

    def clear_history(self, file_path: Path) -> None:
        key = str(file_path)
        entries_key = f"{key}:entries"
        counter_key = f"{key}:counter"
        entries = self.cache.get(entries_key, [])

        for entry_key in entries:
            self.cache.delete(entry_key)

        self.cache.delete(entries_key)
        self.cache.delete(counter_key)


class _InMemoryCache:
    def __init__(self, max_items: int) -> None:
        self._store: dict[str, object] = {}
        self.max_items = max_items

    # diskcache-like API subset
    def get(self, key: str, default=None):
        return self._store.get(key, default)

    def set(self, key: str, value) -> None:
        self._store[key] = value

    def delete(self, key: str) -> None:
        self._store.pop(key, None)
