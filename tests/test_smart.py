"""Test cases for smart cache module."""

import unittest
import time
import cachetools


class TestSmartCache(unittest.TestCase):
    """Test smart cache functionality."""
    
    def test_smart_lru_cache(self):
        """Test SmartLRUCache."""
        cache = cachetools.SmartLRUCache(maxsize=10)
        
        # Test basic cache functionality
        for i in range(20):
            cache[f"key_{i}"] = f"value_{i}"
        
        self.assertEqual(len(cache), 10)
        self.assertNotIn("key_0", cache)
        self.assertIn("key_19", cache)
        
        # Test access history
        history = cache.get_access_history()
        self.assertTrue(len(history) > 0)
        
    def test_smart_lfu_cache(self):
        """Test SmartLFUCache."""
        cache = cachetools.SmartLFUCache(maxsize=10)
        
        # Test basic cache functionality
        for i in range(20):
            cache[f"key_{i}"] = f"value_{i}"
        
        self.assertEqual(len(cache), 10)
        
        # Test access history
        history = cache.get_access_history()
        self.assertTrue(len(history) > 0)
        
    def test_predictive_model(self):
        """Test predictive model."""
        model = cachetools.SimpleARIMAModel(window=2)
        
        # Create some sample history
        now = time.time()
        history = [
            (now - 3600, "key_1", 10),
            (now - 3600, "key_2", 5),
            (now - 7200, "key_1", 8),
            (now - 7200, "key_2", 3),
        ]
        
        model.fit(history)
        predictions = model.predict(horizon=1)
        
        self.assertTrue(len(predictions) > 0)
        self.assertTrue(predictions[0][0] in ["key_1", "key_2"])
        
    def test_resource_monitor(self):
        """Test resource monitor."""
        monitor = cachetools.ResourceMonitor()
        cache = cachetools.LRUCache(maxsize=10)
        
        # Test basic monitoring
        monitor.update(cache)
        
        self.assertIsInstance(monitor.get_memory_usage(), float)
        self.assertIsInstance(monitor.get_cache_hit_rate(), float)
        
    def test_adaptive_scheduler(self):
        """Test adaptive scheduler."""
        cache = cachetools.SmartLRUCache(maxsize=10)
        model = cachetools.SimpleARIMAModel()
        monitor = cachetools.ResourceMonitor()
        scheduler = cachetools.AdaptiveScheduler(cache, model, monitor)
        
        # Test scheduling
        scheduler.schedule()
        
    def test_transaction_support(self):
        """Test transaction support."""
        if cachetools.Transaction is None:
            return  # Skip if transaction support not available
        
        cache = cachetools.LRUCache(maxsize=10)
        
        # Create a transactional cache
        class TransactionalLRUCache(cachetools.TransactionalCacheMixin, cachetools.LRUCache):
            pass
        
        tx_cache = TransactionalLRUCache(maxsize=10)
        
        # Test basic transaction
        with cachetools.Transaction(tx_cache) as tx_id:
            tx_cache["key_1"] = "value_1"
            tx_cache["key_2"] = "value_2"
        
        self.assertIn("key_1", tx_cache)
        self.assertIn("key_2", tx_cache)
        
        # Test rollback
        with cachetools.Transaction(tx_cache) as tx_id:
            tx_cache["key_3"] = "value_3"
            raise Exception("Rollback test")
        
        self.assertNotIn("key_3", tx_cache)
        
    def test_hardware_detector(self):
        """Test hardware detector."""
        if cachetools.HardwareDetector is None:
            return  # Skip if hardware detection not available
        
        detector = cachetools.HardwareDetector()
        detector.detect()
        
        # Check if we got some hardware info
        self.assertIsInstance(detector.platform, str)


if __name__ == "__main__":
    unittest.main()
