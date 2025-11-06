"""Layered cache architecture module."""

import abc
import collections
import threading
import time
import pickle
import os
from typing import Any, Dict, List, Optional, Tuple


class CacheLayer(metaclass=abc.ABCMeta):
    """Abstract base class for cache layers."""

    @abc.abstractmethod
    def get(self, key: Any, default: Any = None) -> Any:
        """Get a value from the cache layer."""
        pass

    @abc.abstractmethod
    def set(self, key: Any, value: Any):
        """Set a value in the cache layer."""
        pass

    @abc.abstractmethod
    def delete(self, key: Any):
        """Delete a key from the cache layer."""
        pass

    @abc.abstractmethod
    def __contains__(self, key: Any) -> bool:
        """Check if a key exists in the cache layer."""
        pass

    @abc.abstractmethod
    def clear(self):
        """Clear the cache layer."""
        pass

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Get the name of the cache layer."""
        pass

    @property
    @abc.abstractmethod
    def priority(self) -> int:
        """Get the priority of the cache layer (lower = higher priority)."""
        pass


class MemoryCacheLayer(CacheLayer):
    """Memory cache layer implementation."""

    def __init__(self, cache_impl, name: str = "memory", priority: int = 1):
        self._cache = cache_impl
        self._name = name
        self._priority = priority
        self._access_count = collections.defaultdict(int)
        self._lock = threading.Lock()

    def get(self, key: Any, default: Any = None) -> Any:
        """Get a value from the memory cache layer."""
        with self._lock:
            value = self._cache.get(key, default)
            if value is not default:
                self._access_count[key] += 1
        return value

    def set(self, key: Any, value: Any):
        """Set a value in the memory cache layer."""
        with self._lock:
            self._cache[key] = value
            self._access_count[key] += 1

    def delete(self, key: Any):
        """Delete a key from the memory cache layer."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
            self._access_count.pop(key, None)

    def __contains__(self, key: Any) -> bool:
        """Check if a key exists in the memory cache layer."""
        return key in self._cache

    def clear(self):
        """Clear the memory cache layer."""
        with self._lock:
            self._cache.clear()
            self._access_count.clear()

    @property
    def name(self) -> str:
        """Get the name of the cache layer."""
        return self._name

    @property
    def priority(self) -> int:
        """Get the priority of the cache layer."""
        return self._priority

    def get_access_count(self, key: Any) -> int:
        """Get the access count for a key."""
        with self._lock:
            return self._access_count.get(key, 0)


class DiskCacheLayer(CacheLayer):
    """Disk cache layer implementation."""

    def __init__(self, cache_dir: str = ".cache", name: str = "disk", priority: int = 2):
        self._cache_dir = cache_dir
        self._name = name
        self._priority = priority
        os.makedirs(self._cache_dir, exist_ok=True)
        self._lock = threading.Lock()

    def _get_filename(self, key: Any) -> str:
        """Get the filename for a key."""
        key_hash = str(hash(key))
        return os.path.join(self._cache_dir, f"cache_{key_hash}.pkl")

    def get(self, key: Any, default: Any = None) -> Any:
        """Get a value from the disk cache layer."""
        filename = self._get_filename(key)
        try:
            with open(filename, "rb") as f:
                return pickle.load(f)
        except (FileNotFoundError, EOFError):
            return default

    def set(self, key: Any, value: Any):
        """Set a value in the disk cache layer."""
        filename = self._get_filename(key)
        with open(filename, "wb") as f:
            pickle.dump(value, f)

    def delete(self, key: Any):
        """Delete a key from the disk cache layer."""
        filename = self._get_filename(key)
        try:
            os.remove(filename)
        except FileNotFoundError:
            pass

    def __contains__(self, key: Any) -> bool:
        """Check if a key exists in the disk cache layer."""
        filename = self._get_filename(key)
        return os.path.exists(filename)

    def clear(self):
        """Clear the disk cache layer."""
        for filename in os.listdir(self._cache_dir):
            if filename.startswith("cache_") and filename.endswith(".pkl"):
                os.remove(os.path.join(self._cache_dir, filename))

    @property
    def name(self) -> str:
        """Get the name of the cache layer."""
        return self._name

    @property
    def priority(self) -> int:
        """Get the priority of the cache layer."""
        return self._priority


class DistributedCacheLayer(CacheLayer):
    """Distributed cache layer implementation (placeholder)."""

    def __init__(self, name: str = "distributed", priority: int = 3):
        self._name = name
        self._priority = priority
        # In a real implementation, this would connect to a distributed cache like Redis
        self._cache = {}

    def get(self, key: Any, default: Any = None) -> Any:
        """Get a value from the distributed cache layer."""
        return self._cache.get(key, default)

    def set(self, key: Any, value: Any):
        """Set a value in the distributed cache layer."""
        self._cache[key] = value

    def delete(self, key: Any):
        """Delete a key from the distributed cache layer."""
        self._cache.pop(key, None)

    def __contains__(self, key: Any) -> bool:
        """Check if a key exists in the distributed cache layer."""
        return key in self._cache

    def clear(self):
        """Clear the distributed cache layer."""
        self._cache.clear()

    @property
    def name(self) -> str:
        """Get the name of the cache layer."""
        return self._name

    @property
    def priority(self) -> int:
        """Get the priority of the cache layer."""
        return self._priority


class MigrationEngine:
    """Data migration engine for layered cache."""

    def __init__(self, layered_cache, migration_interval: float = 300.0, hot_threshold: int = 10):
        self._layered_cache = layered_cache
        self._migration_interval = migration_interval
        self._hot_threshold = hot_threshold
        self._running = False
        self._thread = None
        self._lock = threading.Lock()

    def start(self):
        """Start the migration engine."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._thread = threading.Thread(target=self._migration_loop, daemon=True)
            self._thread.start()

    def stop(self):
        """Stop the migration engine."""
        with self._lock:
            self._running = False
            if self._thread:
                self._thread.join()
                self._thread = None

    def _migration_loop(self):
        """Migration loop."""
        while self._running:
            time.sleep(self._migration_interval)
            self._migrate_data()

    def _migrate_data(self):
        """Migrate data between layers."""
        # Migrate cold data from memory to disk
        memory_layer = self._layered_cache.get_layer("memory")
        if isinstance(memory_layer, MemoryCacheLayer):
            with memory_layer._lock:
                for key, count in list(memory_layer._access_count.items()):
                    if count < self._hot_threshold:
                        # Move to disk
                        value = memory_layer._cache.get(key)
                        if value is not None:
                            self._layered_cache.get_layer("disk").set(key, value)
                            del memory_layer._cache[key]
                            del memory_layer._access_count[key]
                # Reset access counts
                memory_layer._access_count.clear()


class ConsistencyManager:
    """Consistency manager for layered cache."""

    def __init__(self, layered_cache):
        self._layered_cache = layered_cache
        self._lock = threading.Lock()

    def update(self, key: Any, value: Any):
        """Update value across all layers."""
        with self._lock:
            for layer in self._layered_cache.layers:
                layer.set(key, value)

    def delete(self, key: Any):
        """Delete key across all layers."""
        with self._lock:
            for layer in self._layered_cache.layers:
                layer.delete(key)


class LayeredCache:
    """Layered cache implementation."""

    def __init__(self):
        self._layers = []
        self._layer_map = {}
        self._migration_engine = MigrationEngine(self)
        self._consistency_manager = ConsistencyManager(self)

    def add_layer(self, layer: CacheLayer):
        """Add a cache layer."""
        self._layers.append(layer)
        self._layers.sort(key=lambda l: l.priority)
        self._layer_map[layer.name] = layer

    def get_layer(self, name: str) -> Optional[CacheLayer]:
        """Get a cache layer by name."""
        return self._layer_map.get(name)

    def get(self, key: Any, default: Any = None) -> Any:
        """Get a value from the layered cache."""
        for layer in self._layers:
            value = layer.get(key, default)
            if value is not default:
                # Promote to higher layers
                if layer.priority > 1:
                    self._promote(key, value, layer)
                return value
        return default

    def _promote(self, key: Any, value: Any, source_layer: CacheLayer):
        """Promote a value to higher priority layers."""
        for layer in self._layers:
            if layer.priority < source_layer.priority:
                layer.set(key, value)

    def set(self, key: Any, value: Any):
        """Set a value in the layered cache."""
        self._consistency_manager.update(key, value)

    def delete(self, key: Any):
        """Delete a key from the layered cache."""
        self._consistency_manager.delete(key)

    def __contains__(self, key: Any) -> bool:
        """Check if a key exists in the layered cache."""
        for layer in self._layers:
            if key in layer:
                return True
        return False

    def clear(self):
        """Clear all cache layers."""
        for layer in self._layers:
            layer.clear()

    def start_migration(self):
        """Start data migration between layers."""
        self._migration_engine.start()

    def stop_migration(self):
        """Stop data migration between layers."""
        self._migration_engine.stop()

    @property
    def layers(self) -> List[CacheLayer]:
        """Get all cache layers."""
        return self._layers.copy()


class LayeredCacheBuilder:
    """Builder for layered cache."""

    def __init__(self):
        self._layered_cache = LayeredCache()

    def add_memory_layer(self, cache_impl, name: str = "memory", priority: int = 1) -> "LayeredCacheBuilder":
        """Add a memory cache layer."""
        layer = MemoryCacheLayer(cache_impl, name, priority)
        self._layered_cache.add_layer(layer)
        return self

    def add_disk_layer(self, cache_dir: str = ".cache", name: str = "disk", priority: int = 2) -> "LayeredCacheBuilder":
        """Add a disk cache layer."""
        layer = DiskCacheLayer(cache_dir, name, priority)
        self._layered_cache.add_layer(layer)
        return self

    def add_distributed_layer(self, name: str = "distributed", priority: int = 3) -> "LayeredCacheBuilder":
        """Add a distributed cache layer."""
        layer = DistributedCacheLayer(name, priority)
        self._layered_cache.add_layer(layer)
        return self

    def build(self) -> LayeredCache:
        """Build the layered cache."""
        return self._layered_cache
