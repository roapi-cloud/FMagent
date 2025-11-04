"""Shared constants for standalone tool runtime."""

MAX_LIST_FILES = 400
MAX_RESPONSE_LEN_CHAR = 32000
SNIPPET_CONTEXT_WINDOW = 4

CONTENT_TRUNCATED_NOTICE = (
    "<response clipped><NOTE>Due to the max output limit, only part of the full response has been "
    "shown to you.</NOTE>"
)

FILE_CONTENT_TRUNCATED_NOTICE = (
    "<response clipped><NOTE>Due to the max output limit, only part of this file has been shown to you. "
    "To locate specific content, consider using the search tool or request a line range.</NOTE>"
)

DIRECTORY_CONTENT_TRUNCATED_NOTICE = (
    "<response clipped><NOTE>Due to the max output limit, only part of this directory has been shown to you. "
    "Use a depth limit or inspect subdirectories incrementally.</NOTE>"
)
