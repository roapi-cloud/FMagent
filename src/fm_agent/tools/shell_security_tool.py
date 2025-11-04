"""Shell security tool for safe command execution with auditing."""

from pathlib import Path
from typing import override

from .base import Tool, ToolCallArguments, ToolExecResult, ToolParameter
from .shell_security import ShellSecurityAuditor
from .run import run


ShellSecurityToolCommands = [
    "audit_command",
    "execute_safe",
    "check_path_security",
    "get_audit_log",
    "add_to_blacklist",
    "remove_from_blacklist"
]


class ShellSecurityTool(Tool):
    """Tool for secure shell command execution with auditing and validation."""

    def __init__(self, model_provider: str | None = None, root_path: str = ".") -> None:
        super().__init__(model_provider)
        self._auditor = ShellSecurityAuditor(root_path=Path(root_path))
        self._audit_log: list[dict] = []

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "shell_security"

    @override
    def get_description(self) -> str:
        return """Execute shell commands with security auditing and validation.
* Automatically audits commands for security risks
* Blocks dangerous operations like file system destruction, privilege escalation
* Provides safe execution environment with comprehensive logging
* Validates file paths and command patterns

Commands:
- `audit_command`: Check if a command is safe to execute
- `execute_safe`: Execute a command with security validation
- `check_path_security`: Validate file/directory paths for security
- `get_audit_log`: Retrieve recent audit events
- `add_to_blacklist`: Add a command pattern to the blacklist
- `remove_from_blacklist`: Remove a command pattern from the blacklist

Security features:
- Blocks critical commands (rm -rf /, sudo, etc.)
- Validates file paths against dangerous locations
- Logs all security decisions and command executions
- Prevents privilege escalation and system damage
"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                type="string",
                description=f"The security command to execute. Allowed: {', '.join(ShellSecurityToolCommands)}",
                required=True,
                enum=ShellSecurityToolCommands,
            ),
            ToolParameter(
                name="shell_command",
                type="string",
                description="Shell command to audit or execute for audit_command and execute_safe",
            ),
            ToolParameter(
                name="path",
                type="string",
                description="File or directory path to check for check_path_security",
            ),
            ToolParameter(
                name="cwd",
                type="string",
                description="Working directory for command execution (default: current directory)",
            ),
            ToolParameter(
                name="pattern",
                type="string",
                description="Command pattern to add/remove from blacklist",
            ),
            ToolParameter(
                name="limit",
                type="integer",
                description="Maximum number of audit log entries to return (default: 10)",
            ),
        ]

    @override
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        """Execute shell security operations."""
        command = str(arguments.get("command", ""))

        try:
            if command == "audit_command":
                return await self._audit_command(arguments)
            elif command == "execute_safe":
                return await self._execute_safe(arguments)
            elif command == "check_path_security":
                return await self._check_path_security(arguments)
            elif command == "get_audit_log":
                return await self._get_audit_log(arguments)
            elif command == "add_to_blacklist":
                return await self._add_to_blacklist(arguments)
            elif command == "remove_from_blacklist":
                return await self._remove_from_blacklist(arguments)
            else:
                return ToolExecResult(
                    error=f"Unknown command: {command}. Allowed: {', '.join(ShellSecurityToolCommands)}",
                    error_code=-1,
                )
        except Exception as e:
            return ToolExecResult(error=f"Shell security error: {str(e)}", error_code=-1)

    async def _audit_command(self, args: ToolCallArguments) -> ToolExecResult:
        """Audit a shell command for security."""
        shell_command = args.get("shell_command", "").strip()
        cwd = args.get("cwd", ".")

        if not shell_command:
            return ToolExecResult(error="shell_command is required for audit_command", error_code=-1)

        try:
            cwd_path = Path(cwd).resolve()
            audit_result = self._auditor.validate_command(shell_command, cwd_path)

            # Log the audit
            self._audit_log.append({
                "timestamp": audit_result.timestamp,
                "command": shell_command,
                "cwd": str(cwd_path),
                "allowed": audit_result.allowed,
                "blocked_reason": audit_result.blocked_reason,
                "risk_level": audit_result.risk_level,
                "action": "audit"
            })

            # Keep only last 1000 entries
            if len(self._audit_log) > 1000:
                self._audit_log = self._audit_log[-1000:]

            if audit_result.allowed:
                return ToolExecResult(
                    output=f"✅ Command AUDITED and ALLOWED\nRisk Level: {audit_result.risk_level}\nCommand: {shell_command}"
                )
            else:
                return ToolExecResult(
                    output=f"❌ Command BLOCKED\nRisk Level: {audit_result.risk_level}\nReason: {audit_result.blocked_reason}\nCommand: {shell_command}",
                    error_code=1
                )
        except Exception as e:
            return ToolExecResult(error=f"Audit failed: {e}", error_code=-1)

    async def _execute_safe(self, args: ToolCallArguments) -> ToolExecResult:
        """Execute a command with security validation."""
        shell_command = args.get("shell_command", "").strip()
        cwd = args.get("cwd", ".")

        if not shell_command:
            return ToolExecResult(error="shell_command is required for execute_safe", error_code=-1)

        try:
            cwd_path = Path(cwd).resolve()
            audit_result = self._auditor.validate_command(shell_command, cwd_path)

            # Log the audit
            self._audit_log.append({
                "timestamp": audit_result.timestamp,
                "command": shell_command,
                "cwd": str(cwd_path),
                "allowed": audit_result.allowed,
                "blocked_reason": audit_result.blocked_reason,
                "risk_level": audit_result.risk_level,
                "action": "execute_attempt"
            })

            if not audit_result.allowed:
                return ToolExecResult(
                    error=f"Command blocked by security audit: {audit_result.blocked_reason}",
                    error_code=1
                )

            # Execute the command
            result = run(shell_command, cwd=str(cwd_path))

            # Log successful execution
            self._audit_log.append({
                "timestamp": audit_result.timestamp,
                "command": shell_command,
                "cwd": str(cwd_path),
                "allowed": True,
                "risk_level": audit_result.risk_level,
                "action": "execute_success",
                "exit_code": result.returncode
            })

            if result.returncode == 0:
                return ToolExecResult(
                    output=f"✅ Command executed successfully\nExit Code: {result.returncode}\nOutput:\n{result.stdout}"
                )
            else:
                return ToolExecResult(
                    error=f"Command failed with exit code {result.returncode}\nError Output:\n{result.stderr}",
                    error_code=result.returncode
                )

        except Exception as e:
            return ToolExecResult(error=f"Execution failed: {e}", error_code=-1)

    async def _check_path_security(self, args: ToolCallArguments) -> ToolExecResult:
        """Check if a path is secure."""
        path_str = args.get("path", "").strip()

        if not path_str:
            return ToolExecResult(error="path is required for check_path_security", error_code=-1)

        try:
            path = Path(path_str).resolve()
            security_result = self._auditor.check_path_security(path)

            if security_result.allowed:
                return ToolExecResult(
                    output=f"✅ Path is SECURE\nPath: {path}\nRisk Level: {security_result.risk_level}"
                )
            else:
                return ToolExecResult(
                    output=f"❌ Path is UNSAFE\nPath: {path}\nRisk Level: {security_result.risk_level}\nReason: {security_result.blocked_reason}",
                    error_code=1
                )
        except Exception as e:
            return ToolExecResult(error=f"Path check failed: {e}", error_code=-1)

    async def _get_audit_log(self, args: ToolCallArguments) -> ToolExecResult:
        """Get recent audit log entries."""
        limit = args.get("limit", 10)

        if not self._audit_log:
            return ToolExecResult(output="No audit events recorded yet.")

        # Get the most recent entries
        recent_entries = self._audit_log[-limit:] if limit > 0 else self._audit_log

        output_lines = [f"Audit Log (last {len(recent_entries)} events):"]
        for entry in recent_entries:
            status = "✅ ALLOWED" if entry["allowed"] else "❌ BLOCKED"
            output_lines.append(f"\n{status} | {entry['action']} | Risk: {entry['risk_level']}")
            output_lines.append(f"Command: {entry['command']}")
            output_lines.append(f"CWD: {entry['cwd']}")
            if entry.get("blocked_reason"):
                output_lines.append(f"Reason: {entry['blocked_reason']}")
            if entry.get("exit_code") is not None:
                output_lines.append(f"Exit Code: {entry['exit_code']}")

        return ToolExecResult(output="\n".join(output_lines))

    async def _add_to_blacklist(self, args: ToolCallArguments) -> ToolExecResult:
        """Add a command pattern to the blacklist."""
        pattern = args.get("pattern", "").strip()

        if not pattern:
            return ToolExecResult(error="pattern is required for add_to_blacklist", error_code=-1)

        try:
            self._auditor.add_to_blacklist(pattern)
            return ToolExecResult(output=f"Added pattern to blacklist: {pattern}")
        except Exception as e:
            return ToolExecResult(error=f"Failed to add pattern: {e}", error_code=-1)

    async def _remove_from_blacklist(self, args: ToolCallArguments) -> ToolExecResult:
        """Remove a command pattern from the blacklist."""
        pattern = args.get("pattern", "").strip()

        if not pattern:
            return ToolExecResult(error="pattern is required for remove_from_blacklist", error_code=-1)

        try:
            self._auditor.remove_from_blacklist(pattern)
            return ToolExecResult(output=f"Removed pattern from blacklist: {pattern}")
        except Exception as e:
            return ToolExecResult(error=f"Failed to remove pattern: {e}", error_code=-1)