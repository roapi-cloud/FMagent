"""Utility helpers for standalone tools."""
from __future__ import annotations

import subprocess
import time
from typing import Optional, Tuple

from .constants import CONTENT_TRUNCATED_NOTICE, MAX_RESPONSE_LEN_CHAR


def maybe_truncate(
    content: str,
    *,
    truncate_after: int | None = MAX_RESPONSE_LEN_CHAR,
    truncate_notice: str = CONTENT_TRUNCATED_NOTICE,
) -> str:
    """Truncate *content* and append *truncate_notice* if the limit is exceeded."""

    if not truncate_after or len(content) <= truncate_after:
        return content
    return content[:truncate_after] + truncate_notice


def run_shell_local(
    cmd: str,
    *,
    timeout: float | None = 120.0,
    truncate_after: int | None = MAX_RESPONSE_LEN_CHAR,
) -> Tuple[int, str, str]:
    """Run *cmd* locally and return (returncode, stdout, stderr).*"""

    start_time = time.time()
    process = subprocess.Popen(
        cmd,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        elapsed = time.time() - start_time
        raise TimeoutError(f"Command '{cmd}' timed out after {elapsed:.2f} seconds") from None

    rc = process.returncode or 0
    return (
        rc,
        maybe_truncate(stdout, truncate_after=truncate_after),
        maybe_truncate(stderr, truncate_after=truncate_after),
    )
