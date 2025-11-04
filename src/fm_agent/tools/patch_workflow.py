"""Structured diff and patch approval workflow for FM Agent tools."""

from __future__ import annotations

import difflib
import hashlib
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol
from enum import Enum


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"


class DiffFormat(str, Enum):
    UNIFIED = "unified"
    CONTEXT = "context"
    HTML = "html"


@dataclass
class DiffHunk:
    """Represents a single diff hunk."""
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: List[str] = field(default_factory=list)

    @property
    def is_addition(self) -> bool:
        """Check if this hunk is pure addition."""
        return self.old_count == 0 and self.new_count > 0

    @property
    def is_deletion(self) -> bool:
        """Check if this hunk is pure deletion."""
        return self.old_count > 0 and self.new_count == 0

    @property
    def is_modification(self) -> bool:
        """Check if this hunk is modification."""
        return self.old_count > 0 and self.new_count > 0


@dataclass
class StructuredDiff:
    """Structured representation of a diff between two files."""
    file_path: str
    old_content: str
    new_content: str
    hunks: List[DiffHunk] = field(default_factory=list)
    diff_hash: str = ""

    def __post_init__(self):
        """Generate diff hash after initialization."""
        content = f"{self.file_path}\n{self.old_content}\n{self.new_content}"
        self.diff_hash = hashlib.md5(content.encode()).hexdigest()

    @classmethod
    def from_file_change(cls, file_path: str, old_content: str, new_content: str) -> StructuredDiff:
        """Create structured diff from file content change."""
        diff = cls(file_path=file_path, old_content=old_content, new_content=new_content)
        diff._parse_diff()
        return diff

    def _parse_diff(self) -> None:
        """Parse the unified diff and extract hunks."""
        old_lines = self.old_content.splitlines(keepends=True)
        new_lines = self.new_content.splitlines(keepends=True)

        # Generate unified diff
        diff_lines = list(difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=f"a/{self.file_path}",
            tofile=f"b/{self.file_path}",
            lineterm=""
        ))

        # Parse hunks from diff
        current_hunk = None
        for line in diff_lines:
            if line.startswith("@@"):
                # New hunk
                if current_hunk:
                    self.hunks.append(current_hunk)

                # Parse hunk header: @@ -old_start,old_count +new_start,new_count @@
                parts = line.split()
                if len(parts) >= 3:
                    old_part = parts[1]  # -old_start,old_count
                    new_part = parts[2]  # +new_start,new_count

                    old_start, old_count = self._parse_range(old_part)
                    new_start, new_count = self._parse_range(new_part)

                    current_hunk = DiffHunk(
                        old_start=old_start,
                        old_count=old_count,
                        new_start=new_start,
                        new_count=new_count
                    )
            elif current_hunk and line.startswith(('+', '-', ' ')):
                current_hunk.lines.append(line)

        if current_hunk:
            self.hunks.append(current_hunk)

    def _parse_range(self, range_str: str) -> tuple[int, int]:
        """Parse diff range string like '-1,5' or '+1'."""
        if range_str.startswith(('+', '-')):
            range_str = range_str[1:]

        if ',' in range_str:
            start, count = range_str.split(',')
            return int(start), int(count)
        else:
            return int(range_str), 1

    def to_unified_diff(self) -> str:
        """Convert back to unified diff format."""
        old_lines = self.old_content.splitlines(keepends=True)
        new_lines = self.new_content.splitlines(keepends=True)

        return ''.join(difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=f"a/{self.file_path}",
            tofile=f"b/{self.file_path}",
            lineterm=""
        ))

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics of the diff."""
        total_additions = sum(h.new_count for h in self.hunks if h.is_addition)
        total_deletions = sum(h.old_count for h in self.hunks if h.is_deletion)
        total_modifications = len([h for h in self.hunks if h.is_modification])

        return {
            'file_path': self.file_path,
            'total_hunks': len(self.hunks),
            'additions': total_additions,
            'deletions': total_deletions,
            'modifications': total_modifications,
            'diff_hash': self.diff_hash,
        }


@dataclass
class PatchApproval:
    """Represents a patch approval decision."""
    diff_hash: str
    status: ApprovalStatus
    approved_by: Optional[str] = None
    approval_reason: Optional[str] = None
    rejection_reason: Optional[str] = None
    approved_hunks: List[int] = field(default_factory=list)  # Indices of approved hunks
    rejected_hunks: List[int] = field(default_factory=list)  # Indices of rejected hunks
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ApprovalWorkflow(Protocol):
    """Protocol for patch approval workflows."""

    def review_patch(self, diff: StructuredDiff) -> PatchApproval:
        """Review a patch and return approval decision."""
        ...

    def get_pending_approvals(self) -> List[PatchApproval]:
        """Get list of pending approvals."""
        ...


class InteractiveApprovalWorkflow:
    """Interactive workflow for patch approval."""

    def __init__(self):
        self.pending_approvals: Dict[str, PatchApproval] = {}
        self.approved_patches: Dict[str, PatchApproval] = {}

    def review_patch(self, diff: StructuredDiff) -> PatchApproval:
        """Interactive review of a patch."""
        # For now, create a pending approval
        # In a real implementation, this would prompt the user
        approval = PatchApproval(
            diff_hash=diff.diff_hash,
            status=ApprovalStatus.PENDING,
            metadata={
                'file_path': diff.file_path,
                'hunk_count': len(diff.hunks),
                'summary': diff.get_summary(),
            }
        )

        self.pending_approvals[diff.diff_hash] = approval
        return approval

    def approve_patch(self, diff_hash: str, approved_by: str = "user",
                     approval_reason: Optional[str] = None) -> bool:
        """Approve a pending patch."""
        if diff_hash not in self.pending_approvals:
            return False

        approval = self.pending_approvals.pop(diff_hash)
        approval.status = ApprovalStatus.APPROVED
        approval.approved_by = approved_by
        approval.approval_reason = approval_reason
        approval.approved_hunks = list(range(len(approval.metadata.get('hunk_count', 0))))

        self.approved_patches[diff_hash] = approval
        return True

    def reject_patch(self, diff_hash: str, rejection_reason: Optional[str] = None) -> bool:
        """Reject a pending patch."""
        if diff_hash not in self.pending_approvals:
            return False

        approval = self.pending_approvals.pop(diff_hash)
        approval.status = ApprovalStatus.REJECTED
        approval.rejection_reason = rejection_reason

        return True

    def get_pending_approvals(self) -> List[PatchApproval]:
        """Get list of pending approvals."""
        return list(self.pending_approvals.values())

    def get_patch_status(self, diff_hash: str) -> Optional[ApprovalStatus]:
        """Get the status of a patch."""
        if diff_hash in self.pending_approvals:
            return ApprovalStatus.PENDING
        if diff_hash in self.approved_patches:
            return ApprovalStatus.APPROVED
        return None


class AutoApprovalWorkflow:
    """Automatic approval workflow based on rules."""

    def __init__(self, rules: Optional[Dict[str, Any]] = None):
        self.rules = rules or self._default_rules()
        self.approved_patches: Dict[str, PatchApproval] = {}

    def _default_rules(self) -> Dict[str, Any]:
        """Default auto-approval rules."""
        return {
            'max_additions': 10,  # Auto-approve if additions <= 10 lines
            'max_deletions': 5,   # Auto-approve if deletions <= 5 lines
            'max_hunks': 3,       # Auto-approve if hunks <= 3
            'safe_extensions': ['.txt', '.md', '.json'],  # Auto-approve safe file types
            'dangerous_patterns': ['password', 'secret', 'api_key'],  # Never auto-approve
        }

    def review_patch(self, diff: StructuredDiff) -> PatchApproval:
        """Auto-review a patch based on rules."""
        summary = diff.get_summary()
        file_ext = Path(diff.file_path).suffix

        # Check dangerous patterns
        dangerous_content = any(pattern in diff.new_content.lower()
                              for pattern in self.rules['dangerous_patterns'])
        if dangerous_content:
            return PatchApproval(
                diff_hash=diff.diff_hash,
                status=ApprovalStatus.REJECTED,
                rejection_reason="Contains potentially dangerous content",
                metadata={'dangerous_patterns': True}
            )

        # Check auto-approval criteria
        if (summary['additions'] <= self.rules['max_additions'] and
            summary['deletions'] <= self.rules['max_deletions'] and
            summary['total_hunks'] <= self.rules['max_hunks']) or \
           file_ext in self.rules['safe_extensions']:

            approval = PatchApproval(
                diff_hash=diff.diff_hash,
                status=ApprovalStatus.AUTO_APPROVED,
                approved_by="auto_approver",
                approval_reason="Meets auto-approval criteria",
                metadata=summary
            )
            self.approved_patches[diff.diff_hash] = approval
            return approval

        # Requires manual review
        return PatchApproval(
            diff_hash=diff.diff_hash,
            status=ApprovalStatus.PENDING,
            metadata=summary
        )

    def get_pending_approvals(self) -> List[PatchApproval]:
        """Auto-approval doesn't create pending approvals."""
        return []


class PatchManager:
    """Manages the patch approval workflow."""

    def __init__(self, workflow: Optional[ApprovalWorkflow] = None):
        self.workflow = workflow or AutoApprovalWorkflow()
        self.applied_patches: Dict[str, StructuredDiff] = {}

    def submit_patch(self, diff: StructuredDiff) -> PatchApproval:
        """Submit a patch for approval."""
        return self.workflow.review_patch(diff)

    def apply_patch(self, diff: StructuredDiff, approval: PatchApproval) -> bool:
        """Apply an approved patch to the filesystem."""
        if approval.status not in (ApprovalStatus.APPROVED, ApprovalStatus.AUTO_APPROVED):
            return False

        try:
            file_path = Path(diff.file_path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(diff.new_content)

            self.applied_patches[diff.diff_hash] = diff
            return True
        except Exception:
            return False

    def create_patch_from_edit(self, file_path: str, old_content: str, new_content: str) -> StructuredDiff:
        """Create a structured diff from an edit operation."""
        return StructuredDiff.from_file_change(file_path, old_content, new_content)

    def get_patch_history(self) -> List[StructuredDiff]:
        """Get history of applied patches."""
        return list(self.applied_patches.values())

    def rollback_patch(self, diff_hash: str) -> bool:
        """Rollback an applied patch."""
        if diff_hash not in self.applied_patches:
            return False

        diff = self.applied_patches[diff_hash]
        try:
            file_path = Path(diff.file_path)
            file_path.write_text(diff.old_content)
            del self.applied_patches[diff_hash]
            return True
        except Exception:
            return False