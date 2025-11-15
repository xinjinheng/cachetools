import sys
import os

# Add the src directory to the path
src_path = os.path.join(os.path.dirname(__file__), 'src')
sys.path.insert(0, src_path)

print(f"Added {src_path} to path")

# Test imports
print("Testing basic imports...")
try:
    import cachetools
    print(f"✓ cachetools imported: version {cachetools.__version__}")
    
    from cachetools import LRUCache
    print("✓ LRUCache imported")
    
    # Create a basic cache
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    print(f"✓ Basic LRUCache works: {list(cache.keys())}")
    
except Exception as e:
    print(f"❌ Import or basic cache error: {e}")
    import traceback
    traceback.print_exc()

print("\nTesting smart module imports...")
try:
    import cachetools.smart
    print("✓ cachetools.smart imported")
    
    from cachetools.smart import SimpleARIMAModel
    print("✓ SimpleARIMAModel imported")
    
    # Create a simple model
    model = SimpleARIMAModel()
    print("✓ SimpleARIMAModel created")
    
except Exception as e:
    print(f"❌ Smart module error: {e}")
    import traceback
    traceback.print_exc()
