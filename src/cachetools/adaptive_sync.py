"""Adaptive synchronization framework between cache and data sources."""

import abc
import collections
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple


class UpdateFrequency:
    """Update frequency levels."""
    HIGH = "high"  # More than 100 updates per minute
    MEDIUM = "medium"  # 10-100 updates per minute
    LOW = "low"  # Less than 10 updates per minute


class QueryCost:
    """Query cost levels."""
    EXPENSIVE = "expensive"  # High latency or resource intensive
    MODERATE = "moderate"  # Moderate cost
    CHEAP = "cheap"  # Low cost


class ConsistencyLevel:
    """Consistency levels."""
    STRONG = "strong"  # Cache must always be in sync with data source
    EVENTUAL = "eventual"  # Cache can be slightly out of sync
    RELAXED = "relaxed"  # Cache freshness is not critical


class DataSourceFeature:
    """Data source feature model."""

    def __init__(self,
                 update_frequency: str = UpdateFrequency.LOW,
                 query_cost: str = QueryCost.CHEAP,
                 consistency_level: str = ConsistencyLevel.EVENTUAL,
                 data_size: int = 0):
        self.update_frequency = update_frequency
        self.query_cost = query_cost
        self.consistency_level = consistency_level
        self.data_size = data_size


class SyncStrategy(metaclass=abc.ABCMeta):
    """Abstract base class for synchronization strategies."""

    def __init__(self, cache, data_source, **kwargs):
        self.cache = cache
        self.data_source = data_source

    @abc.abstractmethod
    def write(self, key: Any, value: Any):
        """Write to cache and data source."""
        pass

    @abc.abstractmethod
    def delete(self, key: Any):
        """Delete from cache and data source."""
        pass

    @abc.abstractmethod
    def sync(self):
        """Synchronize cache with data source."""
        pass


class WriteThroughStrategy(SyncStrategy):
    """Write-through synchronization strategy."""

    def write(self, key: Any, value: Any):
        """Write to data source first, then cache."""
        # Write to data source
        self.data_source.write(key, value)
        # Write to cache
        self.cache[key] = value

    def delete(self, key: Any):
        """Delete from data source first, then cache."""
        # Delete from data source
        self.data_source.delete(key)
        # Delete from cache
        if key in self.cache:
            del self.cache[key]

    def sync(self):
        """Sync is immediate in write-through strategy."""
        pass


class PassiveInvalidationStrategy(SyncStrategy):
    """Passive invalidation synchronization strategy."""

    def __init__(self, cache, data_source, ttl: int = 3600, **kwargs):
        super().__init__(cache, data_source, **kwargs)
        self.ttl = ttl
        # Register for data source change notifications
        self.data_source.register_change_listener(self._on_data_source_change)

    def write(self, key: Any, value: Any):
        """Write to cache with TTL."""
        self.cache[key] = value

    def delete(self, key: Any):
        """Delete from cache."""
        if key in self.cache:
            del self.cache[key]

    def sync(self):
        """Sync by invalidating expired entries."""
        # Invalidate expired entries (if cache supports TTL)
        if hasattr(self.cache, 'expire'):
            self.cache.expire()

    def _on_data_source_change(self, key: Any):
        """Handle data source change notification."""
        # Invalidate the cache entry
        if key in self.cache:
            del self.cache[key]


class ScheduledSyncStrategy(SyncStrategy):
    """Scheduled synchronization strategy."""

    def __init__(self, cache, data_source, sync_interval: int = 300, **kwargs):
        super().__init__(cache, data_source, **kwargs)
        self.sync_interval = sync_interval
        self._running = False
        self._thread = None

    def write(self, key: Any, value: Any):
        """Write to cache immediately."""
        self.cache[key] = value

    def delete(self, key: Any):
        """Delete from cache immediately."""
        if key in self.cache:
            del self.cache[key]

    def sync(self):
        """Sync cache with data source."""
        # Get all keys from data source and update cache
        all_data = self.data_source.get_all()
        for key, value in all_data.items():
            self.cache[key] = value

    def start(self):
        """Start scheduled sync."""
        if not self._running:
            self._running = True
            self._thread = threading.Thread(target=self._sync_loop, daemon=True)
            self._thread.start()

    def stop(self):
        """Stop scheduled sync."""
        self._running = False
        if self._thread:
            self._thread.join()
            self._thread = None

    def _sync_loop(self):
        """Synchronization loop."""
        while self._running:
            self.sync()
            time.sleep(self.sync_interval)


class SyncStrategyEngine:
    """Sync strategy selection engine."""

    @staticmethod
    def select_strategy(cache, data_source, feature: DataSourceFeature) -> SyncStrategy:
        """Select the best synchronization strategy based on data source features."""
        if feature.consistency_level == ConsistencyLevel.STRONG:
            return WriteThroughStrategy(cache, data_source)
        elif feature.update_frequency == UpdateFrequency.HIGH:
            return PassiveInvalidationStrategy(cache, data_source)
        elif feature.query_cost == QueryCost.EXPENSIVE:
            return ScheduledSyncStrategy(cache, data_source)
        else:
            # Default to passive invalidation with TTL
            return PassiveInvalidationStrategy(cache, data_source)


class ChangeCaptureModule:
    """Change capture module for data sources."""

    def __init__(self):
        self._listeners = []
        self._lock = threading.Lock()

    def register_change_listener(self, listener: Callable[[Any], None]):
        """Register a change listener."""
        with self._lock:
            self._listeners.append(listener)

    def unregister_change_listener(self, listener: Callable[[Any], None]):
        """Unregister a change listener."""
        with self._lock:
            self._listeners.remove(listener)

    def notify_change(self, key: Any):
        """Notify all listeners of a data change."""
        with self._lock:
            for listener in self._listeners:
                listener(key)


class SyncDelayMonitor:
    """Synchronization delay monitor."""

    def __init__(self, max_delay: int = 60):
        self.max_delay = max_delay
        self._change_times = collections.defaultdict(float)
        self._sync_times = collections.defaultdict(float)
        self._lock = threading.Lock()

    def record_change(self, key: Any):
        """Record a data source change."""
        with self._lock:
            self._change_times[key] = time.time()

    def record_sync(self, key: Any):
        """Record a cache synchronization."""
        with self._lock:
            self._sync_times[key] = time.time()

    def check_delay(self, key: Any) -> Optional[float]:
        """Check synchronization delay for a key."""
        with self._lock:
            change_time = self._change_times.get(key)
            sync_time = self._sync_times.get(key)
            if change_time and sync_time:
                return sync_time - change_time
            return None

    def check_all_delays(self) -> Dict[Any, float]:
        """Check delays for all keys."""
        delays = {}
        with self._lock:
            for key in set(self._change_times.keys()) | set(self._sync_times.keys()):
                delay = self.check_delay(key)
                if delay is not None:
                    delays[key] = delay
        return delays

    def get_excessive_delays(self) -> Dict[Any, float]:
        """Get all keys with excessive synchronization delay."""
        delays = self.check_all_delays()
        return {k: v for k, v in delays.items() if v > self.max_delay}


class AdaptiveSyncCacheMixin:
    """Mixin for adaptive cache synchronization."""

    def __init__(self, *args, data_source=None, data_source_feature=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.data_source = data_source
        self.data_source_feature = data_source_feature or DataSourceFeature()
        self.sync_strategy = SyncStrategyEngine.select_strategy(self, self.data_source, self.data_source_feature)
        self.delay_monitor = SyncDelayMonitor()

    def __setitem__(self, key: Any, value: Any):
        """Set item with adaptive synchronization."""
        self.sync_strategy.write(key, value)
        self.delay_monitor.record_sync(key)

    def __delitem__(self, key: Any):
        """Delete item with adaptive synchronization."""
        self.sync_strategy.delete(key)
        self.delay_monitor.record_sync(key)

    def sync(self):
        """Synchronize cache with data source."""
        self.sync_strategy.sync()

    def start_scheduled_sync(self):
        """Start scheduled synchronization if supported."""
        if hasattr(self.sync_strategy, 'start'):
            self.sync_strategy.start()

    def stop_scheduled_sync(self):
        """Stop scheduled synchronization if supported."""
        if hasattr(self.sync_strategy, 'stop'):
            self.sync_strategy.stop()

    def check_sync_delays(self) -> Dict[Any, float]:
        """Check synchronization delays."""
        return self.delay_monitor.check_all_delays()

    def get_excessive_delays(self) -> Dict[Any, float]:
        """Get keys with excessive synchronization delays."""
        return self.delay_monitor.get_excessive_delays()


class AdaptiveSyncLRUCache(AdaptiveSyncCacheMixin, LRUCache):
    """LRU cache with adaptive synchronization."""
    pass


class AdaptiveSyncLFUCache(AdaptiveSyncCacheMixin, LFUCache):
    """LFU cache with adaptive synchronization."""
    pass


class AdaptiveSyncTTLCache(AdaptiveSyncCacheMixin, TTLCache):
    """TTL cache with adaptive synchronization."""
    pass


# Example data source interface
class DataSourceInterface:
    """Example data source interface."""

    def write(self, key: Any, value: Any):
        """Write to data source."""
        pass

    def delete(self, key: Any):
        """Delete from data source."""
        pass

    def get(self, key: Any, default: Any = None) -> Any:
        """Get from data source."""
        pass

    def get_all(self) -> Dict[Any, Any]:
        """Get all data from data source."""
        pass

    def register_change_listener(self, listener: Callable[[Any], None]):
        """Register a change listener."""
        pass

    def unregister_change_listener(self, listener: Callable[[Any], None]):
        """Unregister a change listener."""
        pass
