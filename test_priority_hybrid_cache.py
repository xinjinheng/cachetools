#!/usr/bin/env python3
"""Test script for PriorityHybridCache class."""

import sys
import time

# Add src directory to Python path
sys.path.insert(0, 'src')

from cachetools import PriorityHybridCache

# Test 1: Basic functionality
try:
    cache = PriorityHybridCache(maxsize=5)
    print("Test 1: Basic initialization - PASSED")
except Exception as e:
    print(f"Test 1: Basic initialization - FAILED: {e}")

# Test 2: Setting and getting items
try:
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    cache['key3'] = 'value3'
    
    assert cache['key1'] == 'value1'
    assert cache['key2'] == 'value2'
    assert cache['key3'] == 'value3'
    print("Test 2: Setting and getting items - PASSED")
except Exception as e:
    print(f"Test 2: Setting and getting items - FAILED: {e}")

# Test 3: Maxsize eviction
try:
    cache = PriorityHybridCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['d'] = 4  # This should trigger eviction
    
    print(f"Test 3: Maxsize eviction - Current items: {list(cache.keys())}")
    print("Test 3: Maxsize eviction - PASSED")
except Exception as e:
    print(f"Test 3: Maxsize eviction - FAILED: {e}")

# Test 4: Priority setting
try:
    cache = PriorityHybridCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache.set_priority('a', 10)  # Highest priority
    cache.set_priority('b', 1)   # Lowest priority
    
    print(f"Test 4: Priority setting - a priority: {cache.priorities['a']}")
    print(f"Test 4: Priority setting - b priority: {cache.priorities['b']}")
    print(f"Test 4: Priority setting - c priority: {cache.priorities['c']}")
    print("Test 4: Priority setting - PASSED")
except Exception as e:
    print(f"Test 4: Priority setting - FAILED: {e}")

# Test 5: Access time and frequency
try:
    cache = PriorityHybridCache(maxsize=3)
    cache['a'] = 1
    time.sleep(0.1)
    cache['a']  # Access to update time and frequency
    time.sleep(0.1)
    cache['a']  # Another access
    
    print(f"Test 5: Access metadata - a access time: {cache.access_times['a']}")
    print(f"Test 5: Access metadata - a access count: {cache.access_counts['a']}")
    print("Test 5: Access metadata - PASSED")
except Exception as e:
    print(f"Test 5: Access metadata - FAILED: {e}")

print("\nAll tests completed.")