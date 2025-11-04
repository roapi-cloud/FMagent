"""Shell command security auditing and validation."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set

from .base import ToolError


@dataclass
class SecurityAuditEvent:
    """Audit event for shell command execution."""
    command: str
    cwd: Path
    timestamp: float
    allowed: bool
    blocked_reason: Optional[str] = None
    risk_level: str = "low"  # low, medium, high, critical


class ShellSecurityAuditor:
    """Audits and validates shell commands for security."""

    # Critical commands that are always blocked
    CRITICAL_BLACKLIST = {
        "rm -rf /", "rm -rf /*", "rm -rf ~", "rm -rf *",
        "dd if=", "mkfs", "fdisk", "parted",
        "shutdown", "reboot", "halt", "poweroff",
        "systemctl", "service", "init",
        "passwd", "usermod", "userdel", "groupmod",
        "chmod 777", "chown root", "chown :root",
        "sudo", "su", "doas",
        "curl | bash", "wget | bash", "sh <(", "bash <(",
        "eval", "exec", "source",
        "crontab", "at", "batch",
        "mount", "umount", "fsck",
        "iptables", "ufw", "firewalld",
        "ssh-keygen", "scp", "rsync",
        "wget", "curl", "ftp", "tftp",
        "nc", "ncat", "socat", "telnet",
        "python -c", "python3 -c", "perl -e", "ruby -e",
        "node -e", "php -r",
    }

    # High-risk patterns (require explicit approval)
    HIGH_RISK_PATTERNS = [
        re.compile(r"rm\s+-rf\s+/?\w+"),  # rm -rf with paths
        re.compile(r"chmod\s+777"),  # Full permissions
        re.compile(r"chown\s+root"),  # Change ownership to root
        re.compile(r">\s*/dev/"),  # Redirect to device files
        re.compile(r">\s*/etc/"),  # Redirect to system config
        re.compile(r">\s*/usr/"),  # Redirect to system binaries
        re.compile(r">\s*/var/"),  # Redirect to system data
        re.compile(r"curl\s+.*\|\s*bash"),  # Pipe to bash
        re.compile(r"wget\s+.*\|\s*bash"),  # Pipe to bash
        re.compile(r"pip\s+install\s+.*--user"),  # User installs
        re.compile(r"npm\s+install\s+-g"),  # Global npm installs
        re.compile(r"apt\s+install"),  # System package installs
        re.compile(r"yum\s+install"),  # System package installs
        re.compile(r"brew\s+install"),  # Homebrew installs
    ]

    # Medium-risk patterns (logged but allowed)
    MEDIUM_RISK_PATTERNS = [
        re.compile(r"git\s+clone"),  # Cloning repositories
        re.compile(r"pip\s+install"),  # Python package installs
        re.compile(r"npm\s+install"),  # Node package installs
        re.compile(r"docker\s+run"),  # Docker container execution
        re.compile(r"docker\s+build"),  # Docker builds
        re.compile(r"kubectl"),  # Kubernetes operations
        re.compile(r"aws\s+"),  # AWS CLI commands
        re.compile(r"gcloud\s+"),  # Google Cloud commands
        re.compile(r"az\s+"),  # Azure CLI commands
    ]

    def __init__(self, root_path: Path, audit_log_path: Optional[Path] = None):
        self.root_path = root_path.resolve()
        self.audit_log_path = audit_log_path or (root_path / ".fm_agent_audit.log")

        # Setup audit logging
        self._setup_audit_logging()

        # Custom blacklist (can be extended)
        self.custom_blacklist: Set[str] = set()

    def _setup_audit_logging(self) -> None:
        """Setup audit logging to file."""
        self.audit_logger = logging.getLogger("fm_agent_shell_audit")
        self.audit_logger.setLevel(logging.INFO)

        # Remove existing handlers to avoid duplicates
        for handler in self.audit_logger.handlers[:]:
            self.audit_logger.removeHandler(handler)

        # File handler for audit log
        file_handler = logging.FileHandler(self.audit_log_path)
        file_handler.setLevel(logging.INFO)

        # Custom formatter for audit events
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)

        self.audit_logger.addHandler(file_handler)
        self.audit_logger.propagate = False  # Don't propagate to root logger

    def validate_command(self, command: str, cwd: Path) -> SecurityAuditEvent:
        """
        Validate a shell command for security risks.

        Returns SecurityAuditEvent with validation results.
        """
        import time
        timestamp = time.time()

        # Check critical blacklist first
        if self._is_critical_blacklist(command):
            event = SecurityAuditEvent(
                command=command,
                cwd=cwd,
                timestamp=timestamp,
                allowed=False,
                blocked_reason="Command in critical blacklist",
                risk_level="critical"
            )
            self._log_audit_event(event)
            return event

        # Check custom blacklist
        if command.strip() in self.custom_blacklist:
            event = SecurityAuditEvent(
                command=command,
                cwd=cwd,
                timestamp=timestamp,
                allowed=False,
                blocked_reason="Command in custom blacklist",
                risk_level="high"
            )
            self._log_audit_event(event)
            return event

        # Check high-risk patterns
        high_risk_match = self._check_patterns(command, self.HIGH_RISK_PATTERNS)
        if high_risk_match:
            event = SecurityAuditEvent(
                command=command,
                cwd=cwd,
                timestamp=timestamp,
                allowed=False,
                blocked_reason=f"High-risk pattern detected: {high_risk_match}",
                risk_level="high"
            )
            self._log_audit_event(event)
            return event

        # Check medium-risk patterns (log but allow)
        medium_risk_match = self._check_patterns(command, self.MEDIUM_RISK_PATTERNS)
        risk_level = "medium" if medium_risk_match else "low"

        # Validate paths in command
        path_validation = self._validate_paths(command, cwd)
        if not path_validation["allowed"]:
            event = SecurityAuditEvent(
                command=command,
                cwd=cwd,
                timestamp=timestamp,
                allowed=False,
                blocked_reason=path_validation["reason"],
                risk_level="high"
            )
            self._log_audit_event(event)
            return event

        # Command is allowed
        event = SecurityAuditEvent(
            command=command,
            cwd=cwd,
            timestamp=timestamp,
            allowed=True,
            risk_level=risk_level
        )
        self._log_audit_event(event)
        return event

    def check_path_security(self, path: Path) -> SecurityAuditEvent:
        """
        Check if a path is secure for operations.

        Returns SecurityAuditEvent with path validation results.
        """
        import time
        timestamp = time.time()

        try:
            # Check if path is within root directory
            path.relative_to(self.root_path)

            # Additional path security checks
            if path.is_symlink():
                return SecurityAuditEvent(
                    command=f"path_check:{path}",
                    cwd=self.root_path,
                    timestamp=timestamp,
                    allowed=False,
                    blocked_reason="Symbolic links are not allowed",
                    risk_level="medium"
                )

            # Check for dangerous system paths
            dangerous_paths = ["/etc", "/usr", "/var", "/bin", "/sbin", "/boot", "/sys", "/proc", "/dev"]
            for dangerous in dangerous_paths:
                if str(path).startswith(dangerous):
                    return SecurityAuditEvent(
                        command=f"path_check:{path}",
                        cwd=self.root_path,
                        timestamp=timestamp,
                        allowed=False,
                        blocked_reason=f"Access to system path {dangerous} is restricted",
                        risk_level="high"
                    )

            return SecurityAuditEvent(
                command=f"path_check:{path}",
                cwd=self.root_path,
                timestamp=timestamp,
                allowed=True,
                risk_level="low"
            )

        except ValueError:
            return SecurityAuditEvent(
                command=f"path_check:{path}",
                cwd=self.root_path,
                timestamp=timestamp,
                allowed=False,
                blocked_reason=f"Path escapes allowed root directory: {self.root_path}",
                risk_level="high"
            )
        except Exception as e:
            return SecurityAuditEvent(
                command=f"path_check:{path}",
                cwd=self.root_path,
                timestamp=timestamp,
                allowed=False,
                blocked_reason=f"Path validation error: {e}",
                risk_level="high"
            )

    def _is_critical_blacklist(self, command: str) -> bool:
        """Check if command is in critical blacklist."""
        command_lower = command.lower().strip()
        # Check for exact matches or word boundaries to avoid false positives
        for blocked in self.CRITICAL_BLACKLIST:
            blocked_lower = blocked.lower()
            # Exact match
            if command_lower == blocked_lower:
                return True
            # Word boundary match (to avoid matching "at" in "cat")
            if re.search(r'\b' + re.escape(blocked_lower) + r'\b', command_lower):
                return True
        return False

    def _check_patterns(self, command: str, patterns: List[re.Pattern]) -> Optional[str]:
        """Check command against regex patterns."""
        for pattern in patterns:
            if pattern.search(command):
                return pattern.pattern
        return None

    def _validate_paths(self, command: str, cwd: Path) -> dict:
        """
        Validate that all paths in command are within allowed root.

        Returns dict with 'allowed' bool and optional 'reason' string.
        """
        # Extract potential paths from command
        # This is a simplified implementation - real path extraction would be more sophisticated
        path_indicators = [" ", "=", ">", "<", "|", "&", ";", "`", "$", "(", ")"]

        words = command.split()
        for word in words:
            # Skip flags and short words
            if word.startswith("-") or len(word) < 2:
                continue

            # Check if word looks like a path
            if "/" in word or word.startswith("."):
                try:
                    potential_path = Path(word).resolve()
                    # Allow relative paths from cwd
                    if not word.startswith("/"):
                        potential_path = (cwd / word).resolve()

                    # Check if path is within root
                    potential_path.relative_to(self.root_path)
                except ValueError:
                    return {
                        "allowed": False,
                        "reason": f"Path {word} escapes allowed root directory"
                    }
                except Exception:
                    # If path resolution fails, be conservative and block
                    return {
                        "allowed": False,
                        "reason": f"Invalid path detected: {word}"
                    }

        return {"allowed": True}

    def _log_audit_event(self, event: SecurityAuditEvent) -> None:
        """Log audit event to file."""
        status = "ALLOWED" if event.allowed else "BLOCKED"
        risk = event.risk_level.upper()

        message = (
            f"[{status}] [{risk}] Command: {event.command} | "
            f"CWD: {event.cwd} | "
            f"Reason: {event.blocked_reason or 'N/A'}"
        )

        if event.allowed:
            self.audit_logger.info(message)
        else:
            self.audit_logger.warning(message)

    def add_to_blacklist(self, command: str) -> None:
        """Add a command to the custom blacklist."""
        self.custom_blacklist.add(command.strip())

    def remove_from_blacklist(self, command: str) -> None:
        """Remove a command from the custom blacklist."""
        self.custom_blacklist.discard(command.strip())

    def get_blacklist(self) -> Set[str]:
        """Get the current custom blacklist."""
        return self.custom_blacklist.copy()

    def clear_audit_log(self) -> None:
        """Clear the audit log file."""
        try:
            self.audit_log_path.unlink(missing_ok=True)
            # Re-setup logging to recreate the file
            self._setup_audit_logging()
        except Exception:
            pass  # Best effort