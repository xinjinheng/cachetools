import sys
sys.path.insert(0, 'src')

from cachetools import lru_cache

@lru_cache(maxsize=10)
def test_function(x):
    print(f'Executing test_function({x})')
    return x * 2

print('Testing normal execution:', test_function(5))
print('Testing cache hit:', test_function(5))
