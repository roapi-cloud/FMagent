"""Pytest configuration for fm-agent tests."""
from __future__ import annotations

import sys
from pathlib import Path
import os
import pytest

try:
    import dotenv  # type: ignore
    ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
    if ENV_FILE.exists():
        dotenv.load_dotenv(dotenv_path=ENV_FILE, override=True)
except Exception:  # pragma: no cover
    pass

# Ensure the src directory is on sys.path for local imports without installation.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

# Safety: warn if a secret-looking key is present in tracked .env
ENV_PATH = PROJECT_ROOT / ".env"
if ENV_PATH.exists():
    key = os.getenv("DEEPSEEK_API_KEY")
    if key:
        print(f"[conftest] DEEPSEEK_API_KEY loaded (length={len(key)})")

# Skip network tests by default unless explicitly enabled
def pytest_configure(config):
    config.addinivalue_line("markers", "network: marks tests that require network access")

def pytest_collection_modifyitems(config, items):
    skip_network = pytest.mark.skip(reason="network tests skipped by default")
    for item in items:
        if "network" in item.keywords:
            item.add_marker(skip_network)
