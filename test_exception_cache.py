import time
import random
from cachetools import lru_cache, cachedmethod
from cachetools.keys import hashkey


# Test function cache with exception caching and retry
@lru_cache(maxsize=10, cache_exceptions=(ValueError, TypeError), exception_ttl=5, retry=2, retry_delay=0.5, retry_backoff=2.0)
def test_function(x):
    print(f"Executing test_function({x})")
    if x < 0:
        raise ValueError("Negative value not allowed")
    elif x == 0:
        raise TypeError("Zero value not allowed")
    return x * 2


# Test method cache with exception caching and retry
class TestClass:
    def __init__(self):
        self.cache = {}

    @cachedmethod(lambda self: self.cache, cache_exceptions=(ValueError, TypeError), exception_ttl=5, retry=2, retry_delay=0.5, retry_backoff=2.0)
    def test_method(self, x):
        print(f"Executing test_method({x})")
        if x < 0:
            raise ValueError("Negative value not allowed")
        elif x == 0:
            raise TypeError("Zero value not allowed")
        return x * 3


def test_function_cache():
    print("Testing function cache with exception caching and retry...")
    
    # Test normal execution
    result = test_function(5)
    print(f"test_function(5) = {result}")
    
    # Test cache hit
    result = test_function(5)
    print(f"test_function(5) = {result} (cache hit)")
    
    # Test exception (should be cached)
    try:
        result = test_function(-1)
        print(f"test_function(-1) = {result}")
    except ValueError as e:
        print(f"test_function(-1) raised {e} (cached)")
    
    # Test exception cache hit
    try:
        result = test_function(-1)
        print(f"test_function(-1) = {result}")
    except ValueError as e:
        print(f"test_function(-1) raised {e} (cache hit)")
    
    # Wait for exception cache to expire
    print("Waiting 6 seconds for exception cache to expire...")
    time.sleep(6)
    
    # Test exception cache expired
    try:
        result = test_function(-1)
        print(f"test_function(-1) = {result}")
    except ValueError as e:
        print(f"test_function(-1) raised {e} (cache expired)")
    
    # Test retry mechanism
    print("Testing retry mechanism...")
    attempts = 0
    
    @lru_cache(maxsize=10, retry=2, retry_delay=0.1, retry_backoff=1.0)
    def flaky_function():
        nonlocal attempts
        attempts += 1
        print(f"flaky_function attempt {attempts}")
        if attempts < 3:
            raise ConnectionError("Connection failed")
        return "Success"
    
    try:
        result = flaky_function()
        print(f"flaky_function() = {result} after {attempts} attempts")
    except ConnectionError as e:
        print(f"flaky_function() failed after {attempts} attempts")
    
    print()


def test_method_cache():
    print("Testing method cache with exception caching and retry...")
    
    obj = TestClass()
    
    # Test normal execution
    result = obj.test_method(5)
    print(f"obj.test_method(5) = {result}")
    
    # Test cache hit
    result = obj.test_method(5)
    print(f"obj.test_method(5) = {result} (cache hit)")
    
    # Test exception (should be cached)
    try:
        result = obj.test_method(-1)
        print(f"obj.test_method(-1) = {result}")
    except ValueError as e:
        print(f"obj.test_method(-1) raised {e} (cached)")
    
    # Test exception cache hit
    try:
        result = obj.test_method(-1)
        print(f"obj.test_method(-1) = {result}")
    except ValueError as e:
        print(f"obj.test_method(-1) raised {e} (cache hit)")
    
    # Test cache clear
    obj.test_method.cache_clear()
    print("Cleared method cache")
    
    # Test cache cleared
    result = obj.test_method(5)
    print(f"obj.test_method(5) = {result} (cache cleared)")
    
    print()


if __name__ == "__main__":
    test_function_cache()
    test_method_cache()