"""Unified shell execution abstraction layer."""

from __future__ import annotations

import asyncio
import os
import subprocess
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional

from .base import ToolError, ToolExecResult
from .shell_security import ShellSecurityAuditor


class ExecutionMode(str, Enum):
    """Shell execution modes."""
    ONESHOT = "oneshot"      # Single command execution
    SESSION = "session"      # Persistent shell session


@dataclass
class ShellResult:
    """Unified result for shell operations."""
    success: bool
    returncode: int
    stdout: str
    stderr: str
    execution_time: float
    mode: ExecutionMode
    error: Optional[str] = None


class ShellExecutor(ABC):
    """Abstract base class for shell executors."""

    @abstractmethod
    def execute(self, command: str, cwd: Path, timeout: Optional[float] = None) -> ShellResult:
        """Execute a shell command."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Clean up resources."""
        pass


class OneshotExecutor(ShellExecutor):
    """Executor for one-shot command execution using subprocess."""

    def execute(self, command: str, cwd: Path, timeout: Optional[float] = None) -> ShellResult:
        start_time = time.time()
        try:
            completed = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            execution_time = time.time() - start_time
            return ShellResult(
                success=completed.returncode == 0,
                returncode=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
                execution_time=execution_time,
                mode=ExecutionMode.ONESHOT,
            )
        except subprocess.TimeoutExpired:
            execution_time = time.time() - start_time
            return ShellResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr="",
                execution_time=execution_time,
                mode=ExecutionMode.ONESHOT,
                error=f"Command timed out after {timeout} seconds",
            )
        except Exception as exc:
            execution_time = time.time() - start_time
            return ShellResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr="",
                execution_time=execution_time,
                mode=ExecutionMode.ONESHOT,
                error=f"Failed to execute command: {exc}",
            )

    def close(self) -> None:
        """No resources to clean up."""
        pass


class SessionExecutor(ShellExecutor):
    """Executor for persistent shell sessions."""

    def __init__(self) -> None:
        self._process: Optional[asyncio.subprocess.Process] = None
        self._lock = threading.Lock()

    def execute(self, command: str, cwd: Path, timeout: Optional[float] = 60.0) -> ShellResult:
        # For simplicity, implement synchronous version using asyncio.run()
        # In production, this should be properly integrated with async framework
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(self._execute_async(command, cwd, timeout))
            loop.close()
            return result
        except Exception as exc:
            return ShellResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr="",
                execution_time=0.0,
                mode=ExecutionMode.SESSION,
                error=f"Session execution failed: {exc}",
            )

    async def _execute_async(self, command: str, cwd: Path, timeout: Optional[float]) -> ShellResult:
        start_time = time.time()

        with self._lock:
            if self._process is None:
                await self._start_session(cwd)

            if self._process is None or self._process.returncode is not None:
                return ShellResult(
                    success=False,
                    returncode=-1,
                    stdout="",
                    stderr="",
                    execution_time=time.time() - start_time,
                    mode=ExecutionMode.SESSION,
                    error="Shell session not available",
                )

            try:
                # Send command to shell
                self._process.stdin.write(f"{command}\n".encode())
                await self._process.stdin.drain()

                # Read output (simplified - in production would need more sophisticated parsing)
                output_lines = []
                error_lines = []

                # Wait for command completion signal (simplified)
                await asyncio.sleep(0.1)  # Brief wait for output

                # This is a simplified implementation - real session management
                # would require more sophisticated output parsing and signaling
                execution_time = time.time() - start_time
                return ShellResult(
                    success=True,  # Assume success for session mode
                    returncode=0,
                    stdout="\n".join(output_lines),
                    stderr="\n".join(error_lines),
                    execution_time=execution_time,
                    mode=ExecutionMode.SESSION,
                )

            except Exception as exc:
                execution_time = time.time() - start_time
                return ShellResult(
                    success=False,
                    returncode=-1,
                    stdout="",
                    stderr="",
                    execution_time=execution_time,
                    mode=ExecutionMode.SESSION,
                    error=f"Session command failed: {exc}",
                )

    async def _start_session(self, cwd: Path) -> None:
        """Start a new shell session."""
        try:
            if os.name != "nt":  # Unix-like systems
                self._process = await asyncio.create_subprocess_shell(
                    "/bin/bash",
                    shell=True,
                    cwd=cwd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    preexec_fn=os.setsid,
                )
            else:
                self._process = await asyncio.create_subprocess_shell(
                    "cmd.exe",
                    shell=True,
                    cwd=cwd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
        except Exception:
            self._process = None

    def close(self) -> None:
        """Terminate the shell session."""
        if self._process:
            try:
                self._process.terminate()
                # Give it a moment to terminate gracefully
                time.sleep(0.1)
                if self._process.returncode is None:
                    self._process.kill()
            except Exception:
                pass  # Best effort cleanup
            finally:
                self._process = None


class UnifiedShellTool:
    """Unified shell execution tool with automatic mode selection."""

    def __init__(self, root_path: Path, enable_security: bool = True, audit_log_path: Optional[Path] = None):
        self.root_path = root_path
        self._oneshot_executor = OneshotExecutor()
        self._session_executor = SessionExecutor()
        self._security_auditor = ShellSecurityAuditor(root_path, audit_log_path) if enable_security else None

    def execute_command(
        self,
        command: str,
        timeout: Optional[float] = 60.0,
        use_session: Optional[bool] = None,
    ) -> ToolExecResult:
        """
        Execute a shell command with automatic or manual mode selection.

        Args:
            command: The shell command to execute
            timeout: Timeout in seconds (None for no timeout)
            use_session: Force session mode if True, oneshot if False, auto if None
        """
        # Security audit
        if self._security_auditor:
            audit_result = self._security_auditor.validate_command(command, self.root_path)
            if not audit_result.allowed:
                return ToolExecResult(
                    error=f"Command blocked by security audit: {audit_result.blocked_reason}",
                    error_code=-1,
                    output={
                        "blocked": True,
                        "reason": audit_result.blocked_reason,
                        "risk_level": audit_result.risk_level,
                        "command": command
                    }
                )

        # Auto-detect execution mode based on command characteristics
        if use_session is None:
            use_session = self._should_use_session(command)

        executor = self._session_executor if use_session else self._oneshot_executor

        try:
            result = executor.execute(command, self.root_path, timeout)

            # Convert to ToolExecResult format
            if result.success:
                output = {
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "execution_time": result.execution_time,
                    "mode": result.mode.value,
                }
                return ToolExecResult(output=output)
            else:
                error_msg = result.error or f"Command failed with return code {result.returncode}"
                output = {
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "execution_time": result.execution_time,
                    "mode": result.mode.value,
                }
                return ToolExecResult(error=error_msg, output=output, error_code=result.returncode)

        except Exception as exc:
            return ToolExecResult(error=f"Shell execution error: {exc}", error_code=-1)

    def _should_use_session(self, command: str) -> bool:
        """
        Determine if command should use session mode based on heuristics.

        Session mode is preferred for:
        - Commands that change directory (cd)
        - Commands that set environment variables (export)
        - Multi-line commands
        - Commands with shell control structures (if, for, while)
        """
        command_lower = command.lower().strip()

        # Check for state-changing commands
        state_changing = ["cd ", "export ", "set ", "unset "]

        # Check for control structures
        control_structures = ["if ", "for ", "while ", "case ", "function "]

        # Check for multi-line indicators
        multiline = "\\\n" in command or ";\n" in command or command.count("\n") > 1

        return (
            any(cmd in command_lower for cmd in state_changing) or
            any(struct in command_lower for struct in control_structures) or
            multiline
        )

    def close(self) -> None:
        """Clean up all executors."""
        self._oneshot_executor.close()
        self._session_executor.close()

    # Security management methods
    def add_to_blacklist(self, command: str) -> bool:
        """Add a command to the security blacklist."""
        if self._security_auditor:
            self._security_auditor.add_to_blacklist(command)
            return True
        return False

    def remove_from_blacklist(self, command: str) -> bool:
        """Remove a command from the security blacklist."""
        if self._security_auditor:
            self._security_auditor.remove_from_blacklist(command)
            return True
        return False

    def get_blacklist(self) -> list[str]:
        """Get the current security blacklist."""
        if self._security_auditor:
            return list(self._security_auditor.get_blacklist())
        return []

    def clear_audit_log(self) -> bool:
        """Clear the security audit log."""
        if self._security_auditor:
            self._security_auditor.clear_audit_log()
            return True
        return False