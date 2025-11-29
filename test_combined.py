import sys
sys.path.insert(0, 'src')

from cachetools import lru_cache, cachedmethod
import time

# Test function caching
@lru_cache(maxsize=10, cache_exceptions=Exception, exception_ttl=10, retry=2, retry_delay=0.1)
def test_function(x):
    print(f'Executing test_function({x})')
    if x < 0:
        raise ValueError(f'Negative value: {x}')
    return x * 2

# Test method caching
class TestClass:
    def __init__(self):
        self.cache = lru_cache(maxsize=10)
    
    @cachedmethod(cache=lambda self: self.cache, cache_exceptions=Exception, exception_ttl=10, retry=2, retry_delay=0.1)
    def test_method(self, x):
        print(f'Executing test_method({x})')
        if x < 0:
            raise ValueError(f'Negative value: {x}')
        return x * 3

# Test normal function execution
print('Testing normal function execution:')
print(test_function(5))
print(test_function(5))  # Should hit cache

# Test method execution
print('\nTesting method execution:')
obj = TestClass()
print(obj.test_method(5))
print(obj.test_method(5))  # Should hit cache

# Test exception caching
print('\nTesting exception caching:')
try:
    test_function(-5)
except ValueError as e:
    print(f'Caught exception: {e}')

try:
    test_function(-5)  # Should hit exception cache
except ValueError as e:
    print(f'Caught cached exception: {e}')

# Test method exception caching
print('\nTesting method exception caching:')
try:
    obj.test_method(-5)
except ValueError as e:
    print(f'Caught exception: {e}')

try:
    obj.test_method(-5)  # Should hit exception cache
except ValueError as e:
    print(f'Caught cached exception: {e}')

# Test retry logic
print('\nTesting retry logic:')
attempt_count = 0

@lru_cache(maxsize=10, retry=2, retry_delay=0.1)
def flaky_function():
    global attempt_count
    attempt_count += 1
    print(f'Flaky function attempt {attempt_count}')
    if attempt_count < 3:
        raise RuntimeError('Flaky function failed')
    return 'Success'

try:
    result = flaky_function()
    print(f'Flaky function result: {result}')
    print(f'Total attempts: {attempt_count}')  # Should be 3
    print(flaky_function())  # Should hit cache
except RuntimeError as e:
    print(f'Flaky function failed after retries: {e}')

print('\nAll tests completed!')
