#!/usr/bin/env python3
"""Debug script that writes output to a file."""

import sys
import traceback

# Redirect output to a file
sys.stdout = open('debug_output.txt', 'w')
sys.stderr = open('debug_error.txt', 'w')

try:
    print("Testing TLRUCache...")
    import time
    import cachetools
    
    # Test 1: Import successful
    print("Successfully imported cachetools")
    
    # Test 2: Create cache
    cache = cachetools.TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 10)
    print("Created TLRUCache instance")
    
    # Test 3: Add item
    cache['key1'] = 'value1'
    print("Added 'key1' to cache")
    
    # Test 4: Check if item exists
    if 'key1' in cache:
        print("'key1' is in cache")
    else:
        print("'key1' is not in cache")
    
    # Test 5: Retrieve item
    value = cache['key1']
    print(f"Retrieved 'key1': {value}")
    
    print("All tests passed!")
    
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    traceback.print_exc()
finally:
    # Close files
    sys.stdout.close()
    sys.stderr.close()
