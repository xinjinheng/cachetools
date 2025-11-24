#!/usr/bin/env python3
"""Script to import cachetools from the src directory."""

import os
import sys

# Change to src directory
os.chdir('src')

# Import cachetools
try:
    import cachetools
    print("Successfully imported cachetools from src directory")
except Exception as e:
    print(f"Import failed: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
