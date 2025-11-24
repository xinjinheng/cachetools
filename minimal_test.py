#!/usr/bin/env python3
"""Minimal test script to isolate the import issue."""

import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.abspath('src'))

# Try importing specific classes one by one
try:
    from cachetools import Cache
    print("Imported Cache successfully")
except Exception as e:
    print(f"Failed to import Cache: {e}")

try:
    from cachetools import FIFOCache
    print("Imported FIFOCache successfully")
except Exception as e:
    print(f"Failed to import FIFOCache: {e}")

try:
    from cachetools import LFUCache
    print("Imported LFUCache successfully")
except Exception as e:
    print(f"Failed to import LFUCache: {e}")

try:
    from cachetools import LRUCache
    print("Imported LRUCache successfully")
except Exception as e:
    print(f"Failed to import LRUCache: {e}")

try:
    from cachetools import RRCache
    print("Imported RRCache successfully")
except Exception as e:
    print(f"Failed to import RRCache: {e}")

try:
    from cachetools import TLRUCache
    print("Imported TLRUCache successfully")
except Exception as e:
    print(f"Failed to import TLRUCache: {e}")

try:
    from cachetools import TTLCache
    print("Imported TTLCache successfully")
except Exception as e:
    print(f"Failed to import TTLCache: {e}")

try:
    from cachetools import PriorityHybridCache
    print("Imported PriorityHybridCache successfully")
except Exception as e:
    print(f"Failed to import PriorityHybridCache: {e}")

try:
    from cachetools import cached, cachedmethod
    print("Imported cached and cachedmethod successfully")
except Exception as e:
    print(f"Failed to import cached/cachedmethod: {e}")
