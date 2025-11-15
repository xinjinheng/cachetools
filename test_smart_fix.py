import sys
import os
import time
import threading

# Add the src directory to the path
sys.path.insert(0, os.path.abspath('src'))

# Test imports
print("Testing imports...")
try:
    import cachetools.smart
    print("✓ cachetools.smart imported successfully")
    
    from cachetools.smart import (
        PredictiveModel, SimpleARIMAModel, ResourceMonitor,
        AdaptiveScheduler, SmartCacheMixin, TransactionalCacheMixin, Transaction
    )
    print("✓ All components imported successfully")
    
    # Test SimpleARIMAModel
    print("\nTesting SimpleARIMAModel...")
    model = SimpleARIMAModel()
    
    # Create sample history
    history = []
    now = time.time()
    for i in range(48):
        hour = now - i * 3600
        history.append((hour, f'key_{i % 10}', 10 - abs(i % 20 - 10)))
    
    model.fit(history)
    predictions = model.predict(horizon=24)
    print(f"✓ Model trained and predictions made: {len(predictions)} predictions")
    
    # Test TransactionalCache
    print("\nTesting TransactionalCacheMixin...")
    
    # Create a simple cache with transaction support
    class SimpleCache(dict):
        pass
    
    class TransactionalCache(TransactionalCacheMixin, SimpleCache):
        pass
    
    cache = TransactionalCache()
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    
    # Test transaction
    with Transaction(cache) as tx_id:
        cache['key1'] = 'new_value1'
        cache['key3'] = 'value3'
        # Verify isolation
        assert cache['key1'] == 'new_value1'
    
    assert cache['key1'] == 'new_value1'
    assert cache['key3'] == 'value3'
    print("✓ Transactional cache works correctly")
    
    print("\n✅ All tests passed!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
