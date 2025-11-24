#!/usr/bin/env python3
"""Direct test of the TLRUCache class."""

import time
import cachetools

# Create a simple timer
t = time.time()

# Create a TLRUCache with maxsize=5 and ttu function that adds 10 seconds to current time
cache = cachetools.TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 10)

# Test basic operations
try:
    cache['key1'] = 'value1'
    print(f"Added 'key1' with value 'value1'")
    
    if 'key1' in cache:
        print(f"'key1' is in cache")
        
    value = cache['key1']
    print(f"Retrieved 'key1' with value '{value}'")
    
    cache['key2'] = 'value2'
    print(f"Added 'key2' with value 'value2'")
    
    print(f"Cache contains: {list(cache.keys())}")
    
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
