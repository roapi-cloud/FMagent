"""Standalone linting utilities reused by the editor tools."""
from .base import LintResult
from .linter import DefaultLinter

__all__ = ["DefaultLinter", "LintResult"]
