"""Standalone shell command execution tool."""
from __future__ import annotations

import subprocess
from typing import Dict

from .registry import ToolContext, ToolResult, register_tool


@register_tool("run_shell_cmd")
def run_shell_cmd(context: ToolContext, params: Dict[str, object]) -> ToolResult:
    """Execute a shell command inside the provided root directory.

    Parameters (inside *params*):
    - ``command`` (str, required): command string to execute.
    - ``timeout`` (int | float, optional): seconds before terminating the command
      (defaults to 60 seconds; set to ``None`` to disable).
    """

    command = params.get("command")
    if not command or not isinstance(command, str):
        return ToolResult(ok=False, error="'command' must be a non-empty string")

    timeout_param = params.get("timeout", 60)
    timeout = None
    if timeout_param is not None:
        try:
            timeout = float(timeout_param)
            if timeout <= 0:
                return ToolResult(ok=False, error="timeout must be positive")
        except (TypeError, ValueError):
            return ToolResult(ok=False, error="timeout must be a number or null")

    try:
        completed = subprocess.run(
            command,
            shell=True,
            cwd=context.root_path,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return ToolResult(ok=False, error=f"Command timed out after {timeout} seconds")
    except Exception as exc:  # pragma: no cover - defensive
        return ToolResult(ok=False, error=f"Failed to run command: {exc}")

    output = {
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }
    ok = completed.returncode == 0
    return ToolResult(ok=ok, output=output, error=None if ok else "Command exited with non-zero status")
