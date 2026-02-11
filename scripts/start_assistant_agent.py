#!/usr/bin/env python3
"""Start DSCore Assistant Agent."""
import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from agents.dscore_assistant.main import main

if __name__ == "__main__":
    main()
