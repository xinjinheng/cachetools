"""Test all features of the enhanced cachetools library."""

import time
import random
from cachetools import (
    # Basic caches
    LRUCache, LFUCache, TTLCache,
    # Dynamic cache capacity adjustment
    DynamicLRUCache, DynamicLFUCache, DynamicTTLCache,
    # Transactional cache operations
    TransactionalLRUCache, TransactionalLFUCache, TransactionalTTLCache, IsolationLevel,
    # Layered cache architecture
    LayeredCache, LayeredCacheBuilder, MemoryCacheLayer, DiskCacheLayer, DistributedCacheLayer,
    # Key optimization and conflict prevention
    StaticKeyAnalyzer, SmartKeyGenerator, KeyConflictDetector, KeyOptimizationSuggestor,
    OptimizedLRUCache, OptimizedLFUCache, OptimizedTTLCache, optimized_hashkey, optimized_methodkey,
    # Adaptive synchronization
    DataSourceFeature, SyncStrategy, WriteThroughStrategy, PassiveInvalidationStrategy, ScheduledSyncStrategy,
    SyncStrategyEngine, ChangeCaptureModule, SyncDelayMonitor, AdaptiveSyncLRUCache, AdaptiveSyncLFUCache,
    AdaptiveSyncTTLCache, DataSourceInterface, UpdateFrequency, QueryCost, ConsistencyLevel
)


def test_dynamic_cache():
    """Test dynamic cache capacity adjustment."""
    print("Testing dynamic cache capacity adjustment...")
    cache = DynamicLRUCache(maxsize=50)
    cache.start_dynamic_adjustment()
    
    # Test basic functionality
    for i in range(100):
        cache[i] = f"value_{i}"
    
    time.sleep(2)
    
    metrics = cache.get_metrics()
    print(f"Dynamic cache metrics: {metrics}")
    
    cache.stop_dynamic_adjustment()
    print("✓ Dynamic cache test completed")


def test_transactional_cache():
    """Test transactional cache operations."""
    print("\nTesting transactional cache operations...")
    cache = TransactionalLRUCache(maxsize=50)
    
    # Test basic transaction
    with cache.begin_transaction() as txn:
        txn.set("key1", "value1")
        txn.set("key2", "value2")
        txn.delete("key1")
    
    print(f"key1 in cache: {'key1' in cache}")
    print(f"key2 in cache: {'key2' in cache}")
    
    # Test rollback
    with cache.begin_transaction() as txn:
        txn.set("key3", "value3")
        txn.set("key4", "value4")
        raise Exception("Rollback test")
    
    print(f"key3 in cache: {'key3' in cache}")
    print(f"key4 in cache: {'key4' in cache}")
    
    print("✓ Transactional cache test completed")


def test_layered_cache():
    """Test layered cache architecture."""
    print("\nTesting layered cache architecture...")
    
    # Build a layered cache
    builder = LayeredCacheBuilder()
    builder.add_memory_layer(LRUCache(maxsize=10))
    builder.add_disk_layer(cache_dir=".test_cache")
    builder.add_distributed_layer()
    
    cache = builder.build()
    cache.start_migration()
    
    # Test basic functionality
    cache.set("key1", "value1")
    cache.set("key2", "value2")
    
    print(f"Get key1: {cache.get('key1')}")
    print(f"Get key2: {cache.get('key2')}")
    
    cache.stop_migration()
    cache.clear()
    
    import os
    import shutil
    if os.path.exists(".test_cache"):
        shutil.rmtree(".test_cache")
    
    print("✓ Layered cache test completed")


def test_key_optimization():
    """Test key optimization and conflict prevention."""
    print("\nTesting key optimization and conflict prevention...")
    
    cache = OptimizedLRUCache(maxsize=50)
    
    # Test optimized key generation
    @cached(cache, key=optimized_hashkey)
    def add(a, b):
        return a + b
    
    result1 = add(1, 2)
    result2 = add(1, 2)
    
    print(f"add(1, 2) = {result1}")
    print(f"Cache hits after second call: {cache.cache_info().hits}")
    
    # Test key statistics
    stats = cache.get_key_statistics()
    print(f"Key statistics: {stats}")
    
    # Test key suggestions
    suggestions = cache.get_key_suggestions()
    if suggestions:
        print(f"Key optimization suggestions: {suggestions}")
    
    print("✓ Key optimization test completed")


def test_adaptive_sync():
    """Test adaptive synchronization."""
    print("\nTesting adaptive synchronization...")
    
    # Create a mock data source
    class MockDataSource(DataSourceInterface):
        def __init__(self):
            self.data = {}
            self.listeners = []
        
        def write(self, key, value):
            self.data[key] = value
            self.notify_change(key)
        
        def delete(self, key):
            del self.data[key]
            self.notify_change(key)
        
        def get(self, key, default=None):
            return self.data.get(key, default)
        
        def get_all(self):
            return self.data.copy()
        
        def register_change_listener(self, listener):
            self.listeners.append(listener)
        
        def unregister_change_listener(self, listener):
            self.listeners.remove(listener)
        
        def notify_change(self, key):
            for listener in self.listeners:
                listener(key)
    
    data_source = MockDataSource()
    feature = DataSourceFeature(
        update_frequency=UpdateFrequency.MEDIUM,
        query_cost=QueryCost.MODERATE,
        consistency_level=ConsistencyLevel.EVENTUAL
    )
    
    cache = AdaptiveSyncLRUCache(maxsize=50, data_source=data_source, data_source_feature=feature)
    
    # Test write-through
    cache["key1"] = "value1"
    print(f"Data source key1: {data_source.get('key1')}")
    print(f"Cache key1: {cache.get('key1')}")
    
    # Test data source change notification
    data_source.write("key1", "updated_value1")
    time.sleep(0.5)
    print(f"Cache key1 after data source update: {cache.get('key1')}")
    
    print("✓ Adaptive synchronization test completed")


if __name__ == "__main__":
    print("Testing all features of the enhanced cachetools library...")
    print("=" * 60)
    
    try:
        # test_dynamic_cache()  # Requires psutil, which is not installed
        test_transactional_cache()
        test_layered_cache()
        test_key_optimization()
        test_adaptive_sync()
        
        print("\n" + "=" * 60)
        print("✓ All tests completed successfully!")
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
