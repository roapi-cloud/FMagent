"""Unified edit kernel with plugin system for file editing operations."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from jsonpath_ng import parse as jsonpath_parse
from jsonpath_ng.exceptions import JSONPathError

from .plugins import EditPlugin, HistoryPlugin, LintPlugin, PathSecurityPlugin


@dataclass
class EditResult:
    """Unified result for edit operations."""
    success: bool
    message: str
    path: str
    operation: str
    content: Optional[str] = None
    old_content: Optional[str] = None
    new_content: Optional[str] = None
    lint_results: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None


class EditKernel:
    """Unified edit kernel with plugin support."""

    def __init__(self, root_path: Path, plugins: Optional[List[EditPlugin]] = None):
        self.root_path = root_path.resolve()
        self.plugins = plugins or []

    def add_plugin(self, plugin: EditPlugin) -> None:
        """Add a plugin to the kernel."""
        self.plugins.append(plugin)

    def get_plugin(self, name: str) -> Optional[EditPlugin]:
        """Get plugin by name."""
        for plugin in self.plugins:
            if plugin.name() == name:
                return plugin
        return None

    def execute(self, operation: str, path: Path, **kwargs) -> EditResult:
        """Execute edit operation with plugins."""
        try:
            # Pre-edit hooks
            for plugin in self.plugins:
                plugin.pre_edit(path, operation, **kwargs)

            # Execute operation
            if operation == "view":
                result = self._view(path, **kwargs)
            elif operation == "create":
                result = self._create(path, **kwargs)
            elif operation == "str_replace":
                result = self._str_replace(path, **kwargs)
            elif operation == "insert":
                result = self._insert(path, **kwargs)
            elif operation == "json_view":
                result = self._json_view(path, **kwargs)
            elif operation == "json_set":
                result = self._json_set(path, **kwargs)
            elif operation == "json_add":
                result = self._json_add(path, **kwargs)
            elif operation == "json_remove":
                result = self._json_remove(path, **kwargs)
            elif operation == "json_append":
                result = self._json_append(path, **kwargs)
            elif operation == "json_upsert":
                result = self._json_upsert(path, **kwargs)
            else:
                result = EditResult(
                    success=False,
                    message=f"Unsupported operation: {operation}",
                    path=str(path),
                    operation=operation,
                    error=f"Unsupported operation: {operation}"
                )

            # Post-edit hooks
            for plugin in self.plugins:
                plugin.post_edit(path, operation, result, **kwargs)

            return result

        except Exception as e:
            return EditResult(
                success=False,
                message=f"Edit operation failed: {str(e)}",
                path=str(path),
                operation=operation,
                error=str(e)
            )

    def _view(self, path: Path, view_range: Optional[List[int]] = None) -> EditResult:
        """View file or directory content."""
        if path.is_dir():
            if view_range:
                raise ValueError("view_range not supported for directories")
            # Directory listing logic
            entries = []
            for child in sorted(path.rglob("*")):
                if not any(part.startswith(".") for part in child.relative_to(self.root_path).parts):
                    rel_path = child.relative_to(self.root_path)
                    entries.append(str(rel_path) + ("/" if child.is_dir() else ""))
            content = "\n".join(entries[:100])  # Limit entries
            return EditResult(
                success=True,
                message=f"Directory listing for {path.relative_to(self.root_path)}",
                path=str(path),
                operation="view",
                content=content
            )

        # File view
        content = path.read_text(encoding="utf-8")
        if view_range:
            lines = content.splitlines()
            start, end = view_range[0] - 1, view_range[1] if view_range[1] != -1 else len(lines)
            content = "\n".join(lines[start:end])

        return EditResult(
            success=True,
            message=f"File content for {path.relative_to(self.root_path)}",
            path=str(path),
            operation="view",
            content=content
        )

    def _create(self, path: Path, file_text: str) -> EditResult:
        """Create new file."""
        if path.exists():
            raise ValueError(f"File already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file_text, encoding="utf-8")
        return EditResult(
            success=True,
            message=f"File created: {path.relative_to(self.root_path)}",
            path=str(path),
            operation="create",
            new_content=file_text
        )

    def _str_replace(self, path: Path, old_str: str, new_str: str = "") -> EditResult:
        """String replacement."""
        content = path.read_text(encoding="utf-8")
        if old_str not in content:
            raise ValueError(f"old_str not found in {path}")
        if content.count(old_str) > 1:
            raise ValueError(f"old_str appears multiple times in {path}")

        old_content = content
        new_content = content.replace(old_str, new_str)
        path.write_text(new_content, encoding="utf-8")

        return EditResult(
            success=True,
            message=f"String replaced in {path.relative_to(self.root_path)}",
            path=str(path),
            operation="str_replace",
            old_content=old_content,
            new_content=new_content
        )

    def _insert(self, path: Path, insert_line: int, new_str: str) -> EditResult:
        """Insert text at line."""
        content = path.read_text(encoding="utf-8")
        lines = content.splitlines(True)
        if insert_line < 0 or insert_line > len(lines):
            raise ValueError(f"Invalid insert_line: {insert_line}")

        old_content = content
        new_lines = new_str.splitlines(True)
        updated_lines = lines[:insert_line] + new_lines + lines[insert_line:]
        new_content = "".join(updated_lines)
        path.write_text(new_content, encoding="utf-8")

        return EditResult(
            success=True,
            message=f"Text inserted in {path.relative_to(self.root_path)}",
            path=str(path),
            operation="insert",
            old_content=old_content,
            new_content=new_content
        )

    def _json_view(self, path: Path, json_path: Optional[str] = None) -> EditResult:
        """View JSON content."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if json_path:
            try:
                expr = jsonpath_parse(json_path)
                matches = expr.find(data)
                content = json.dumps([match.value for match in matches], indent=2)
            except JSONPathError as e:
                raise ValueError(f"Invalid JSONPath: {e}")
        else:
            content = json.dumps(data, indent=2)

        return EditResult(
            success=True,
            message=f"JSON content for {path.relative_to(self.root_path)}",
            path=str(path),
            operation="json_view",
            content=content
        )

    def _json_set(self, path: Path, json_path: str, value: Any) -> EditResult:
        """Set JSON value."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        old_content = json.dumps(data, indent=2)

        try:
            expr = jsonpath_parse(json_path)
            expr.update(data, value)
        except JSONPathError as e:
            raise ValueError(f"Invalid JSONPath: {e}")

        new_content = json.dumps(data, indent=2)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return EditResult(
            success=True,
            message=f"JSON value set in {path.relative_to(self.root_path)}",
            path=str(path),
            operation="json_set",
            old_content=old_content,
            new_content=new_content
        )

    def _json_add(self, path: Path, json_path: str, value: Any) -> EditResult:
        """Add to JSON structure."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        old_content = json.dumps(data, indent=2)

        try:
            expr = jsonpath_parse(json_path)
            matches = expr.find(data)
            if not matches:
                raise ValueError(f"JSONPath not found: {json_path}")

            for match in matches:
                if isinstance(match.value, dict):
                    # Add to object - need key from value
                    if isinstance(value, dict) and len(value) == 1:
                        key, val = next(iter(value.items()))
                        match.value[key] = val
                    else:
                        raise ValueError("For object add, value must be {key: value}")
                elif isinstance(match.value, list):
                    # Add to array
                    match.value.append(value)
                else:
                    raise ValueError("Can only add to objects or arrays")

        except JSONPathError as e:
            raise ValueError(f"Invalid JSONPath: {e}")

        new_content = json.dumps(data, indent=2)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return EditResult(
            success=True,
            message=f"JSON element added in {path.relative_to(self.root_path)}",
            path=str(path),
            operation="json_add",
            old_content=old_content,
            new_content=new_content
        )

    def _json_remove(self, path: Path, json_path: str) -> EditResult:
        """Remove from JSON structure."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        old_content = json.dumps(data, indent=2)

        try:
            expr = jsonpath_parse(json_path)
            removed = expr.filter(lambda x: True, data)  # Remove matching elements
            if not removed:
                raise ValueError(f"JSONPath not found: {json_path}")
        except JSONPathError as e:
            raise ValueError(f"Invalid JSONPath: {e}")

        new_content = json.dumps(data, indent=2)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return EditResult(
            success=True,
            message=f"JSON element removed from {path.relative_to(self.root_path)}",
            path=str(path),
            operation="json_remove",
            old_content=old_content,
            new_content=new_content
        )

    def _json_append(self, path: Path, json_path: str, value: Any) -> EditResult:
        """Append to JSON array."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        old_content = json.dumps(data, indent=2)

        try:
            expr = jsonpath_parse(json_path)
            matches = expr.find(data)
            if not matches:
                raise ValueError(f"JSONPath not found: {json_path}")

            for match in matches:
                if isinstance(match.value, list):
                    # Append to array
                    match.value.append(value)
                else:
                    raise ValueError("Can only append to arrays")

        except JSONPathError as e:
            raise ValueError(f"Invalid JSONPath: {e}")

        new_content = json.dumps(data, indent=2)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return EditResult(
            success=True,
            message=f"JSON element appended in {path.relative_to(self.root_path)}",
            path=str(path),
            operation="json_append",
            old_content=old_content,
            new_content=new_content
        )

    def _json_upsert(self, path: Path, json_path: str, value: Any) -> EditResult:
        """Upsert JSON value (update if exists, insert if not)."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        old_content = json.dumps(data, indent=2)

        try:
            expr = jsonpath_parse(json_path)
            matches = expr.find(data)

            if matches:
                # Path exists, update it
                expr.update(data, value)
                operation_msg = "updated"
            else:
                # Path doesn't exist, need to create it
                self._create_path_and_set(data, json_path, value)
                operation_msg = "created"

        except JSONPathError as e:
            raise ValueError(f"Invalid JSONPath: {e}")

        new_content = json.dumps(data, indent=2)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return EditResult(
            success=True,
            message=f"JSON element {operation_msg} in {path.relative_to(self.root_path)}",
            path=str(path),
            operation="json_upsert",
            old_content=old_content,
            new_content=new_content
        )

    def _create_path_and_set(self, data: Any, json_path: str, value: Any) -> None:
        """Create nested path in JSON data and set value."""
        # Remove leading $ if present
        if json_path.startswith('$'):
            json_path = json_path[1:]

        # Split path into components
        parts = []
        current = ""
        in_brackets = False

        for char in json_path:
            if char == '.' and not in_brackets:
                if current:
                    parts.append(current)
                    current = ""
            elif char == '[':
                in_brackets = True
                if current:
                    parts.append(current)
                    current = ""
                current += char
            elif char == ']':
                in_brackets = False
                current += char
                parts.append(current)
                current = ""
            else:
                current += char

        if current:
            parts.append(current)

        # Navigate/create path
        current_obj = data
        for i, part in enumerate(parts):
            if part.startswith('[') and part.endswith(']'):
                # Array access
                index_str = part[1:-1]
                if index_str == '*':
                    raise ValueError("Wildcard not supported for upsert")
                try:
                    index = int(index_str)
                except ValueError:
                    raise ValueError(f"Invalid array index: {index_str}")

                if i == len(parts) - 1:
                    # Last part, set value
                    if not isinstance(current_obj, list):
                        raise ValueError("Cannot set array index on non-array")
                    while len(current_obj) <= index:
                        current_obj.append(None)
                    current_obj[index] = value
                else:
                    # Intermediate part
                    if not isinstance(current_obj, list):
                        raise ValueError("Cannot access array index on non-array")
                    while len(current_obj) <= index:
                        current_obj.append({} if isinstance(parts[i+1], str) and not parts[i+1].startswith('[') else [])
                    current_obj = current_obj[index]

            else:
                # Object property access
                if i == len(parts) - 1:
                    # Last part, set value
                    if not isinstance(current_obj, dict):
                        raise ValueError("Cannot set property on non-object")
                    current_obj[part] = value
                else:
                    # Intermediate part
                    if not isinstance(current_obj, dict):
                        raise ValueError("Cannot access property on non-object")
                    if part not in current_obj:
                        # Create intermediate object/array based on next part
                        next_part = parts[i+1]
                        if next_part.startswith('['):
                            current_obj[part] = []
                        else:
                            current_obj[part] = {}
                    current_obj = current_obj[part]