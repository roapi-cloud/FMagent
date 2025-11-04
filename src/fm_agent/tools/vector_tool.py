"""Vector search tool for semantic similarity search."""

from pathlib import Path
from typing import override, List, Optional

from .base import Tool, ToolCallArguments, ToolExecResult, ToolParameter
from .vector import ChromaVectorStore, VectorEntry


VectorSearchToolCommands = [
    "add_entry",
    "add_batch",
    "search_similar",
    "get_entry",
    "delete_entry",
    "count_entries",
    "clear_all",
    "list_collections"
]


class VectorSearchTool(Tool):
    """Tool for semantic vector search and storage using ChromaDB."""

    def __init__(
        self,
        model_provider: str | None = None,
        collection_name: str = "fm_agent_vectors",
        persist_directory: str = "data/vectors"
    ) -> None:
        super().__init__(model_provider)
        self.collection_name = collection_name
        self.persist_directory = Path(persist_directory)

        # Initialize vector store
        try:
            self._store = ChromaVectorStore(
                collection_name=collection_name,
                persist_directory=self.persist_directory
            )
        except ImportError as e:
            raise RuntimeError(f"Vector search tool requires chromadb: {e}")

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "vector_search"

    @override
    def get_description(self) -> str:
        return """Perform semantic vector search and storage operations.
* Store and retrieve vector embeddings with associated metadata and content
* Search for semantically similar content using vector similarity
* Persistent storage using ChromaDB backend
* Useful for finding related code, documentation, or knowledge

Commands:
- `add_entry`: Store a single vector entry with content and metadata
- `add_batch`: Store multiple vector entries at once
- `search_similar`: Find entries similar to query content
- `get_entry`: Retrieve a specific entry by ID
- `delete_entry`: Remove an entry by ID
- `count_entries`: Get total number of stored entries
- `clear_all`: Remove all entries from the collection
- `list_collections`: Show available collections

Note: This tool requires chromadb to be installed.
"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                type="string",
                description=f"The command to execute. Allowed: {', '.join(VectorSearchToolCommands)}",
                required=True,
                enum=VectorSearchToolCommands,
            ),
            ToolParameter(
                name="entry_id",
                type="string",
                description="Entry ID for add_entry, get_entry, and delete_entry commands",
            ),
            ToolParameter(
                name="content",
                type="string",
                description="Text content for add_entry command",
            ),
            ToolParameter(
                name="vector",
                type="array",
                description="Vector embedding as list of floats for add_entry",
                items={"type": "number"},
            ),
            ToolParameter(
                name="metadata",
                type="object",
                description="Metadata dictionary for add_entry command",
            ),
            ToolParameter(
                name="entries",
                type="array",
                description="List of entry objects for add_batch command",
                items={
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "content": {"type": "string"},
                        "vector": {"type": "array", "items": {"type": "number"}},
                        "metadata": {"type": "object"}
                    }
                }
            ),
            ToolParameter(
                name="query_vector",
                type="array",
                description="Query vector for search_similar command",
                items={"type": "number"},
            ),
            ToolParameter(
                name="query_content",
                type="string",
                description="Query content for search_similar command (alternative to query_vector)",
            ),
            ToolParameter(
                name="limit",
                type="integer",
                description="Maximum number of results to return (default: 10)",
            ),
        ]

    @override
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        """Execute vector search operations."""
        command = str(arguments.get("command", ""))

        try:
            if command == "add_entry":
                return await self._add_entry(arguments)
            elif command == "add_batch":
                return await self._add_batch(arguments)
            elif command == "search_similar":
                return await self._search_similar(arguments)
            elif command == "get_entry":
                return await self._get_entry(arguments)
            elif command == "delete_entry":
                return await self._delete_entry(arguments)
            elif command == "count_entries":
                return await self._count_entries(arguments)
            elif command == "clear_all":
                return await self._clear_all(arguments)
            elif command == "list_collections":
                return await self._list_collections(arguments)
            else:
                return ToolExecResult(
                    error=f"Unknown command: {command}. Allowed: {', '.join(VectorSearchToolCommands)}",
                    error_code=-1,
                )
        except Exception as e:
            return ToolExecResult(error=f"Vector search error: {str(e)}", error_code=-1)

    async def _add_entry(self, args: ToolCallArguments) -> ToolExecResult:
        """Add a single vector entry."""
        entry_id = args.get("entry_id", "").strip()
        content = args.get("content", "").strip()
        vector = args.get("vector")
        metadata = args.get("metadata", {})

        if not entry_id:
            return ToolExecResult(error="entry_id is required for add_entry", error_code=-1)
        if not content:
            return ToolExecResult(error="content is required for add_entry", error_code=-1)
        if not vector or not isinstance(vector, list):
            return ToolExecResult(error="vector (list of floats) is required for add_entry", error_code=-1)

        try:
            import numpy as np
            vector_array = np.array(vector)
        except Exception as e:
            return ToolExecResult(error=f"Invalid vector format: {e}", error_code=-1)

        entry = VectorEntry(
            id=entry_id,
            vector=vector_array,
            metadata=metadata,
            content=content
        )

        try:
            self._store.add(entry)
            self._store.persist()
            return ToolExecResult(
                output=f"Successfully added vector entry: {entry_id}\nContent: {content[:100]}{'...' if len(content) > 100 else ''}\nMetadata: {metadata}"
            )
        except Exception as e:
            return ToolExecResult(error=f"Failed to add entry: {e}", error_code=-1)

    async def _add_batch(self, args: ToolCallArguments) -> ToolExecResult:
        """Add multiple vector entries."""
        entries_data = args.get("entries", [])

        if not entries_data or not isinstance(entries_data, list):
            return ToolExecResult(error="entries (list of entry objects) is required for add_batch", error_code=-1)

        try:
            import numpy as np
            entries = []
            for entry_data in entries_data:
                vector_array = np.array(entry_data["vector"])
                entry = VectorEntry(
                    id=entry_data["id"],
                    vector=vector_array,
                    metadata=entry_data.get("metadata", {}),
                    content=entry_data["content"]
                )
                entries.append(entry)

            self._store.add_batch(entries)
            self._store.persist()
            return ToolExecResult(output=f"Successfully added {len(entries)} vector entries")
        except Exception as e:
            return ToolExecResult(error=f"Failed to add batch: {e}", error_code=-1)

    async def _search_similar(self, args: ToolCallArguments) -> ToolExecResult:
        """Search for similar vectors."""
        query_vector = args.get("query_vector")
        query_content = args.get("query_content", "").strip()
        limit = args.get("limit", 10)

        if query_vector and isinstance(query_vector, list):
            try:
                import numpy as np
                search_vector = np.array(query_vector)
            except Exception as e:
                return ToolExecResult(error=f"Invalid query_vector format: {e}", error_code=-1)
        elif query_content:
            # For now, return an error - in a real implementation, you'd embed the content
            return ToolExecResult(
                error="query_content search requires embedding model integration. Use query_vector instead.",
                error_code=-1
            )
        else:
            return ToolExecResult(
                error="Either query_vector (list of floats) or query_content (string) is required for search_similar",
                error_code=-1
            )

        try:
            results = self._store.search(search_vector, limit=limit)

            if not results:
                return ToolExecResult(output="No similar entries found.")

            output_lines = [f"Found {len(results)} similar entries:"]
            for i, entry in enumerate(results, 1):
                output_lines.append(f"\n{i}. ID: {entry.id}")
                output_lines.append(f"   Content: {entry.content[:150]}{'...' if len(entry.content) > 150 else ''}")
                output_lines.append(f"   Metadata: {entry.metadata}")

            return ToolExecResult(output="\n".join(output_lines))
        except Exception as e:
            return ToolExecResult(error=f"Search failed: {e}", error_code=-1)

    async def _get_entry(self, args: ToolCallArguments) -> ToolExecResult:
        """Get a specific entry by ID."""
        entry_id = args.get("entry_id", "").strip()
        if not entry_id:
            return ToolExecResult(error="entry_id is required for get_entry", error_code=-1)

        entry = self._store.get(entry_id)
        if entry:
            return ToolExecResult(
                output=f"Entry ID: {entry.id}\nContent: {entry.content}\nMetadata: {entry.metadata}\nVector shape: {entry.vector.shape}"
            )
        else:
            return ToolExecResult(error=f"Entry not found: {entry_id}", error_code=-1)

    async def _delete_entry(self, args: ToolCallArguments) -> ToolExecResult:
        """Delete an entry by ID."""
        entry_id = args.get("entry_id", "").strip()
        if not entry_id:
            return ToolExecResult(error="entry_id is required for delete_entry", error_code=-1)

        success = self._store.delete(entry_id)
        if success:
            self._store.persist()
            return ToolExecResult(output=f"Successfully deleted entry: {entry_id}")
        else:
            return ToolExecResult(error=f"Failed to delete entry: {entry_id}", error_code=-1)

    async def _count_entries(self, args: ToolCallArguments) -> ToolExecResult:
        """Get total number of entries."""
        count = self._store.count()
        return ToolExecResult(output=f"Total entries in collection '{self.collection_name}': {count}")

    async def _clear_all(self, args: ToolCallArguments) -> ToolExecResult:
        """Clear all entries."""
        try:
            self._store.clear()
            self._store.persist()
            return ToolExecResult(output=f"Cleared all entries from collection '{self.collection_name}'")
        except Exception as e:
            return ToolExecResult(error=f"Failed to clear collection: {e}", error_code=-1)

    async def _list_collections(self, args: ToolCallArguments) -> ToolExecResult:
        """List available collections."""
        try:
            # This is a simplified implementation - in practice you'd list all collections
            collections = [self.collection_name]
            return ToolExecResult(output=f"Available collections: {', '.join(collections)}")
        except Exception as e:
            return ToolExecResult(error=f"Failed to list collections: {e}", error_code=-1)