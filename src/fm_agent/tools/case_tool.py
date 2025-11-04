"""Case knowledge base tool for problem-solution storage and retrieval."""

from pathlib import Path
from typing import override

from .base import Tool, ToolCallArguments, ToolExecResult, ToolParameter
from .case import ProblemCase, FileCaseProvider


CaseKnowledgeToolCommands = [
    "store_case",
    "get_case",
    "search_cases",
    "find_similar_cases",
    "update_case",
    "delete_case",
    "list_cases"
]


class CaseKnowledgeTool(Tool):
    """Tool for managing a case knowledge base of problem-solution pairs."""

    def __init__(self, model_provider: str | None = None, storage_path: str = "data/cases") -> None:
        super().__init__(model_provider)
        self._provider = FileCaseProvider(storage_path=storage_path)

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "case_knowledge_base"

    @override
    def get_description(self) -> str:
        return """Manage a knowledge base of problem-solution cases.
* Store and retrieve problem-solution pairs with tags and context
* Search cases by keywords, tags, or similarity
* Useful for learning from past solutions and avoiding repeated problems

Commands:
- `store_case`: Store a new problem-solution case
- `get_case`: Retrieve a specific case by ID
- `search_cases`: Search cases by query and optional tags
- `find_similar_cases`: Find cases similar to a problem description
- `update_case`: Update an existing case
- `delete_case`: Remove a case from the knowledge base
- `list_cases`: List cases with optional tag filtering

All operations are persistent and state is maintained across sessions.
"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                type="string",
                description=f"The command to execute. Allowed: {', '.join(CaseKnowledgeToolCommands)}",
                required=True,
                enum=CaseKnowledgeToolCommands,
            ),
            ToolParameter(
                name="case_id",
                type="string",
                description="Case ID for get_case, update_case, and delete_case commands",
            ),
            ToolParameter(
                name="problem_description",
                type="string",
                description="Problem description for store_case and find_similar_cases commands",
            ),
            ToolParameter(
                name="solution",
                type="string",
                description="Solution text for store_case and update_case commands",
            ),
            ToolParameter(
                name="tags",
                type="array",
                description="List of tags for categorizing cases",
                items={"type": "string"},
            ),
            ToolParameter(
                name="query",
                type="string",
                description="Search query for search_cases command",
            ),
            ToolParameter(
                name="updates",
                type="object",
                description="Update object for update_case command (e.g., {'solution': 'new solution', 'tags': ['tag1', 'tag2']})",
            ),
            ToolParameter(
                name="limit",
                type="integer",
                description="Maximum number of results to return (default: 10 for search, 50 for list)",
            ),
        ]

    @override
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        """Execute case knowledge base operations."""
        command = str(arguments.get("command", ""))

        try:
            if command == "store_case":
                return await self._store_case(arguments)
            elif command == "get_case":
                return await self._get_case(arguments)
            elif command == "search_cases":
                return await self._search_cases(arguments)
            elif command == "find_similar_cases":
                return await self._find_similar_cases(arguments)
            elif command == "update_case":
                return await self._update_case(arguments)
            elif command == "delete_case":
                return await self._delete_case(arguments)
            elif command == "list_cases":
                return await self._list_cases(arguments)
            else:
                return ToolExecResult(
                    error=f"Unknown command: {command}. Allowed: {', '.join(CaseKnowledgeToolCommands)}",
                    error_code=-1,
                )
        except Exception as e:
            return ToolExecResult(error=f"Case knowledge base error: {str(e)}", error_code=-1)

    async def _store_case(self, args: ToolCallArguments) -> ToolExecResult:
        """Store a new case."""
        problem = args.get("problem_description", "").strip()
        solution = args.get("solution", "").strip()
        tags = args.get("tags", [])

        if not problem or not solution:
            return ToolExecResult(
                error="Both problem_description and solution are required for store_case",
                error_code=-1,
            )

        case = ProblemCase(
            id="",  # Will be auto-generated
            problem_description=problem,
            solution=solution,
            tags=tags,
        )

        success = await self._provider.store_case(case)
        if success:
            return ToolExecResult(
                output=f"Successfully stored case with ID: {case.id}\nProblem: {problem[:100]}...\nTags: {tags}"
            )
        else:
            return ToolExecResult(error="Failed to store case", error_code=-1)

    async def _get_case(self, args: ToolCallArguments) -> ToolExecResult:
        """Retrieve a specific case."""
        case_id = args.get("case_id", "").strip()
        if not case_id:
            return ToolExecResult(error="case_id is required for get_case", error_code=-1)

        case = await self._provider.get_case(case_id)
        if case:
            return ToolExecResult(
                output=f"Case ID: {case.id}\nProblem: {case.problem_description}\nSolution: {case.solution}\nTags: {case.tags}\nCreated: {case.created_at}\nUpdated: {case.updated_at}"
            )
        else:
            return ToolExecResult(error=f"Case not found: {case_id}", error_code=-1)

    async def _search_cases(self, args: ToolCallArguments) -> ToolExecResult:
        """Search cases by query and tags."""
        query = args.get("query", "").strip()
        tags = args.get("tags", [])
        limit = args.get("limit", 10)

        results = await self._provider.search_cases(query=query, tags=tags, limit=limit)

        if not results:
            return ToolExecResult(output="No cases found matching the search criteria.")

        output_lines = [f"Found {len(results)} case(s):"]
        for i, case in enumerate(results, 1):
            output_lines.append(f"\n{i}. ID: {case.id}")
            output_lines.append(f"   Problem: {case.problem_description[:100]}{'...' if len(case.problem_description) > 100 else ''}")
            output_lines.append(f"   Solution: {case.solution[:100]}{'...' if len(case.solution) > 100 else ''}")
            output_lines.append(f"   Tags: {case.tags}")
            output_lines.append(f"   Similarity: {case.similarity_score:.2f}")

        return ToolExecResult(output="\n".join(output_lines))

    async def _find_similar_cases(self, args: ToolCallArguments) -> ToolExecResult:
        """Find cases similar to a problem description."""
        problem = args.get("problem_description", "").strip()
        limit = args.get("limit", 5)

        if not problem:
            return ToolExecResult(error="problem_description is required for find_similar_cases", error_code=-1)

        results = await self._provider.find_similar_cases(problem_description=problem, limit=limit)

        if not results:
            return ToolExecResult(output="No similar cases found.")

        output_lines = [f"Found {len(results)} similar case(s):"]
        for i, case in enumerate(results, 1):
            output_lines.append(f"\n{i}. ID: {case.id}")
            output_lines.append(f"   Problem: {case.problem_description[:150]}{'...' if len(case.problem_description) > 150 else ''}")
            output_lines.append(f"   Solution: {case.solution[:150]}{'...' if len(case.solution) > 150 else ''}")
            output_lines.append(f"   Tags: {case.tags}")

        return ToolExecResult(output="\n".join(output_lines))

    async def _update_case(self, args: ToolCallArguments) -> ToolExecResult:
        """Update an existing case."""
        case_id = args.get("case_id", "").strip()
        updates = args.get("updates", {})

        if not case_id:
            return ToolExecResult(error="case_id is required for update_case", error_code=-1)

        if not updates:
            return ToolExecResult(error="updates object is required for update_case", error_code=-1)

        success = await self._provider.update_case(case_id, updates)
        if success:
            return ToolExecResult(output=f"Successfully updated case: {case_id}")
        else:
            return ToolExecResult(error=f"Failed to update case: {case_id}", error_code=-1)

    async def _delete_case(self, args: ToolCallArguments) -> ToolExecResult:
        """Delete a case."""
        case_id = args.get("case_id", "").strip()
        if not case_id:
            return ToolExecResult(error="case_id is required for delete_case", error_code=-1)

        success = await self._provider.delete_case(case_id)
        if success:
            return ToolExecResult(output=f"Successfully deleted case: {case_id}")
        else:
            return ToolExecResult(error=f"Failed to delete case: {case_id}", error_code=-1)

    async def _list_cases(self, args: ToolCallArguments) -> ToolExecResult:
        """List cases with optional filtering."""
        tags = args.get("tags", [])
        limit = args.get("limit", 50)

        results = await self._provider.list_cases(tags=tags, limit=limit)

        if not results:
            return ToolExecResult(output="No cases found.")

        output_lines = [f"Total cases: {len(results)}"]
        for i, case in enumerate(results, 1):
            output_lines.append(f"\n{i}. ID: {case.id}")
            output_lines.append(f"   Problem: {case.problem_description[:80]}{'...' if len(case.problem_description) > 80 else ''}")
            output_lines.append(f"   Tags: {case.tags}")
            output_lines.append(f"   Created: {case.created_at.strftime('%Y-%m-%d %H:%M')}")

        return ToolExecResult(output="\n".join(output_lines))