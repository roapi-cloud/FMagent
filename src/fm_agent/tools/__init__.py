# Copyright (c) 2025 ByteDance Ltd. and/or its affiliates
# SPDX-License-Identifier: MIT

"""Tools module for FM Agent."""

from .base import Tool, ToolCall, ToolExecutor, ToolResult, ToolCallParser
from .bash_tool import BashTool
from .edit_tool import TextEditorTool
from .json_edit_tool import JSONEditTool
from .ckg_tool import CKGTool
from .case_tool import CaseKnowledgeTool
from .vector_tool import VectorSearchTool
from .shell_security_tool import ShellSecurityTool
from .sequential_thinking_tool import SequentialThinkingTool
from .task_done_tool import TaskDoneTool
from .view_directory_tool import ViewDirectoryTool
from .file_view_tool import FileViewTool
from .search_tool import SearchTool
from .git_tools_tool import GitToolsTool
from .python_structure_tool import PythonStructureTool
from .shell_cmd_tool import ShellCmdTool
from .oh_editor_tool import OHEditorTool
from .knowledge_tools_tool import BuildKnowledgeTool, SearchKnowledgeTool
from .dev_knowledge_tool import DevKnowledgeFetchTool, DevKnowledgeListTool
from . import standalone

__all__ = [
    "Tool",
    "ToolResult",
    "ToolCall",
    "ToolExecutor",
    "ToolCallParser",
    "BashTool",
    "TextEditorTool",
    "JSONEditTool",
    "CKGTool",
    "CaseKnowledgeTool",
    "VectorSearchTool",
    "ShellSecurityTool",
    "SequentialThinkingTool",
    "TaskDoneTool",
    "ViewDirectoryTool",
    "FileViewTool",
    "SearchTool",
    "GitToolsTool",
    "PythonStructureTool",
    "ShellCmdTool",
    "OHEditorTool",
    "BuildKnowledgeTool",
    "SearchKnowledgeTool",
    "DevKnowledgeFetchTool",
    "DevKnowledgeListTool",
    "standalone",
]


tools_registry: dict[str, type[Tool]] = {
    "bash": BashTool,
    "str_replace_based_edit_tool": TextEditorTool,
    "json_edit_tool": JSONEditTool,
    "ckg": CKGTool,
    "case_knowledge_base": CaseKnowledgeTool,
    "vector_search": VectorSearchTool,
    "shell_security": ShellSecurityTool,
    "sequentialthinking": SequentialThinkingTool,
    "task_done": TaskDoneTool,
    "view_directory": ViewDirectoryTool,
    "view_file": FileViewTool,
    "search_files": SearchTool,
    "git_diff": GitToolsTool,
    "python_structure": PythonStructureTool,
    "run_shell_cmd": ShellCmdTool,
    "oh_editor": OHEditorTool,
    "build_knowledge": BuildKnowledgeTool,
    "search_knowledge": SearchKnowledgeTool,
    "dev_knowledge_fetch": DevKnowledgeFetchTool,
    "dev_knowledge_list": DevKnowledgeListTool,
}
