#!/usr/bin/env python3
"""
Standalone script to analyze duplicates in Immich.

This script can be run directly without installing the package.
"""

import sys
from pathlib import Path

# Add src to path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent / "src"))

from immich_dupe_resolver.main import main

if __name__ == "__main__":
    main()