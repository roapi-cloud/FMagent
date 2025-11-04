"""Standalone tool registry and pilots for FM Agent.

Tools in this package are intentionally decoupled from LangChain so they can run
independently via the lightweight runner (see `runner.py`).
"""

from .registry import ToolContext, ToolResult, register_tool, get_tool, list_tools

# Import pilot tools so they register with the registry on package import.
from . import view_directory as _view_directory  # noqa: F401
from . import shell as _shell  # noqa: F401
from . import file_view as _file_view  # noqa: F401
from . import search as _search  # noqa: F401
from . import python_structure as _python_structure  # noqa: F401
from . import git_tools as _git_tools  # noqa: F401
from . import oh_editor as _oh_editor  # noqa: F401
from . import knowledge_tools as _knowledge_tools  # noqa: F401
from . import dev_knowledge as _dev_knowledge  # noqa: F401

__all__ = [
    "ToolContext",
    "ToolResult",
    "register_tool",
    "get_tool",
    "list_tools",
]
