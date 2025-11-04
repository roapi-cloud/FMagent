"""File-based case provider implementation."""

import json
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid

from .base import ProblemCase, CaseProvider


class FileCaseProvider(CaseProvider):
    """File-based implementation of CaseProvider using JSON files."""

    def __init__(self, storage_path: str = "data/cases"):
        """Initialize the file-based case provider.

        Args:
            storage_path: Directory path to store case files
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._cases_file = self.storage_path / "cases.json"
        self._index_file = self.storage_path / "index.json"
        self._lock = asyncio.Lock()

        # Initialize storage files if they don't exist
        if not self._cases_file.exists():
            self._cases_file.write_text("{}")
        if not self._index_file.exists():
            self._index_file.write_text("{}")

    async def _load_cases(self) -> Dict[str, ProblemCase]:
        """Load all cases from storage."""
        try:
            data = json.loads(self._cases_file.read_text())
            return {case_id: ProblemCase.from_dict(case_data)
                   for case_id, case_data in data.items()}
        except (json.JSONDecodeError, FileNotFoundError):
            return {}

    async def _save_cases(self, cases: Dict[str, ProblemCase]) -> None:
        """Save all cases to storage."""
        data = {case_id: case.to_dict() for case_id, case in cases.items()}
        self._cases_file.write_text(json.dumps(data, indent=2, ensure_ascii=False))

    async def _load_index(self) -> Dict[str, List[str]]:
        """Load the search index (tag -> case_ids mapping)."""
        try:
            return json.loads(self._index_file.read_text())
        except (json.JSONDecodeError, FileNotFoundError):
            return {}

    async def _save_index(self, index: Dict[str, List[str]]) -> None:
        """Save the search index."""
        self._index_file.write_text(json.dumps(index, indent=2, ensure_ascii=False))

    async def _update_index(self, case: ProblemCase) -> None:
        """Update the search index for a case."""
        index = await self._load_index()
        case_id = case.id

        # Remove old tag associations
        for tag_list in index.values():
            if case_id in tag_list:
                tag_list.remove(case_id)

        # Add new tag associations
        for tag in case.tags:
            if tag not in index:
                index[tag] = []
            if case_id not in index[tag]:
                index[tag].append(case_id)

        await self._save_index(index)

    async def store_case(self, case: ProblemCase) -> bool:
        """Store a new case in the knowledge base."""
        async with self._lock:
            try:
                cases = await self._load_cases()

                # Generate ID if not provided
                if not case.id:
                    case.id = str(uuid.uuid4())

                # Set timestamps
                now = datetime.now()
                if not case.created_at:
                    case.created_at = now
                case.updated_at = now

                cases[case.id] = case
                await self._save_cases(cases)
                await self._update_index(case)
                return True
            except Exception:
                return False

    async def get_case(self, case_id: str) -> Optional[ProblemCase]:
        """Retrieve a case by its ID."""
        async with self._lock:
            cases = await self._load_cases()
            return cases.get(case_id)

    async def search_cases(
        self,
        query: str,
        tags: Optional[List[str]] = None,
        limit: int = 10
    ) -> List[ProblemCase]:
        """Search for cases by query and optional tags."""
        async with self._lock:
            cases = await self._load_cases()
            results = []

            for case in cases.values():
                # Check tags filter
                if tags and not any(tag in case.tags for tag in tags):
                    continue

                # Simple text search in problem description and solution
                search_text = f"{case.problem_description} {case.solution}".lower()
                if query.lower() in search_text:
                    results.append(case)

            # Sort by relevance (simple length-based for now)
            results.sort(key=lambda c: len(c.problem_description) + len(c.solution), reverse=True)
            return results[:limit]

    async def find_similar_cases(
        self,
        problem_description: str,
        limit: int = 5
    ) -> List[ProblemCase]:
        """Find cases similar to the given problem description."""
        # For now, use simple text matching
        # In a real implementation, this would use semantic similarity
        return await self.search_cases(problem_description, limit=limit)

    async def update_case(self, case_id: str, updates: Dict[str, Any]) -> bool:
        """Update an existing case."""
        async with self._lock:
            try:
                cases = await self._load_cases()
                if case_id not in cases:
                    return False

                case = cases[case_id]

                # Update fields
                for key, value in updates.items():
                    if hasattr(case, key):
                        setattr(case, key, value)

                case.updated_at = datetime.now()
                cases[case_id] = case

                await self._save_cases(cases)
                await self._update_index(case)
                return True
            except Exception:
                return False

    async def delete_case(self, case_id: str) -> bool:
        """Delete a case from the knowledge base."""
        async with self._lock:
            try:
                cases = await self._load_cases()
                if case_id not in cases:
                    return False

                case = cases.pop(case_id)
                await self._save_cases(cases)

                # Update index
                index = await self._load_index()
                for tag_list in index.values():
                    if case_id in tag_list:
                        tag_list.remove(case_id)
                await self._save_index(index)

                return True
            except Exception:
                return False

    async def list_cases(
        self,
        tags: Optional[List[str]] = None,
        limit: int = 50
    ) -> List[ProblemCase]:
        """List cases, optionally filtered by tags."""
        async with self._lock:
            cases = await self._load_cases()
            results = list(cases.values())

            if tags:
                results = [case for case in results
                          if any(tag in case.tags for tag in tags)]

            # Sort by creation date (newest first)
            results.sort(key=lambda c: c.created_at, reverse=True)
            return results[:limit]