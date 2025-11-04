#!/usr/bin/env python3
"""Quick launcher for FM Agent CLI without installation."""

import sys
import os
from pathlib import Path

# Add src to path
project_root = Path(__file__).parent
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

# Import and run the CLI
from fm_agent_cli import main

if __name__ == "__main__":
    main()