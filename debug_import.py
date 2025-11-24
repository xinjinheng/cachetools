#!/usr/bin/env python3
"""Simple script to debug import issues with traceback."""

import sys
import traceback

# Add src directory to Python path
sys.path.insert(0, 'src')

try:
    import cachetools
    print("Successfully imported cachetools")
except Exception as e:
    print(f"Import failed: {type(e).__name__}: {e}")
    traceback.print_exc()
