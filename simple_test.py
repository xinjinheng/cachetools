#!/usr/bin/env python3
"""Simple test script to verify basic functionality."""

# Add src directory to path
import sys
sys.path.insert(0, 'd:\\share\\part-time\\aicode-gsb\\trae\\cachetools\\src')

# Try to import cachetools
print("Importing cachetools...")
try:
    import cachetools
    print("Successfully imported cachetools")
    
    # Test cache creation
    print("Creating LRUCache...")
    cache = cachetools.LRUCache(maxsize=5)
    print("Created cache:", cache)
    
    # Test adding items
    print("Adding items to cache...")
    cache['a'] = 1
    cache['b'] = 2
    print("Cache items:", dict(cache))
    
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
