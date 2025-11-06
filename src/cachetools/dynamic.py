"""Dynamic cache capacity adjustment module."""

import abc
import collections
import threading
import time
# Make psutil an optional dependency
try:
    import psutil
except ImportError:
    psutil = None
from typing import Callable, Dict, List, Optional, Tuple


class MetricsCollector(metaclass=abc.ABCMeta):
    """Abstract base class for metrics collection."""

    @abc.abstractmethod
    def collect(self) -> Dict[str, float]:
        """Collect and return metrics."""
        pass


class SystemMetricsCollector(MetricsCollector):
    """System metrics collector."""

    def collect(self) -> Dict[str, float]:
        """Collect system metrics."""
        if psutil is None:
            return {
                'cpu_percent': 0.0,
                'memory_percent': 0.0
            }
        cpu_percent = psutil.cpu_percent()
        memory_percent = psutil.virtual_memory().percent
        return {
            'cpu_percent': cpu_percent,
            'memory_percent': memory_percent
        }


class CacheMetricsCollector(MetricsCollector):
    """Cache metrics collector."""

    def __init__(self, cache):
        self.cache = cache
        self.hits = 0
        self.misses = 0
        self.last_reset_time = time.time()

    def collect(self) -> Dict[str, float]:
        """Collect cache metrics."""
        currsize = self.cache.currsize
        maxsize = self.cache.maxsize
        hit_rate = self.hits / (self.hits + self.misses) if (self.hits + self.misses) > 0 else 0.0
        return {
            'cache_hits': self.hits,
            'cache_misses': self.misses,
            'cache_hit_rate': hit_rate,
            'cache_currsize': currsize,
            'cache_maxsize': maxsize
        }

    def record_hit(self):
        """Record a cache hit."""
        self.hits += 1

    def record_miss(self):
        """Record a cache miss."""
        self.misses += 1

    def reset(self):
        """Reset metrics."""
        self.hits = 0
        self.misses = 0
        self.last_reset_time = time.time()


class PredictionModel(metaclass=abc.ABCMeta):
    """Abstract base class for prediction models."""

    @abc.abstractmethod
    def predict(self, metrics_history: List[Dict[str, float]]) -> float:
        """Predict future cache demand."""
        pass


class ARIMAPredictionModel(PredictionModel):
    """ARIMA prediction model."""

    def predict(self, metrics_history: List[Dict[str, float]]) -> float:
        """Predict future cache demand using ARIMA."""
        # Simplified implementation for demonstration purposes
        if not metrics_history:
            return 0.0
        # Use moving average as a simple prediction
        recent_sizes = [m['cache_currsize'] for m in metrics_history[-10:]]
        return sum(recent_sizes) / len(recent_sizes) if recent_sizes else 0.0


class CapacityAdjustmentEngine:
    """Capacity adjustment engine."""

    def __init__(self,
                 metrics_collectors: List[MetricsCollector],
                 prediction_model: PredictionModel,
                 min_size: int = 10,
                 max_size: int = 1000,
                 adjustment_interval: float = 60.0):
        self.metrics_collectors = metrics_collectors
        self.prediction_model = prediction_model
        self.min_size = min_size
        self.max_size = max_size
        self.adjustment_interval = adjustment_interval
        self.metrics_history = collections.deque(maxlen=100)
        self._running = False
        self._thread = None
        self._lock = threading.Lock()

    def start(self):
        """Start the capacity adjustment engine."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._thread = threading.Thread(target=self._adjustment_loop, daemon=True)
            self._thread.start()

    def stop(self):
        """Stop the capacity adjustment engine."""
        with self._lock:
            self._running = False
            if self._thread:
                self._thread.join()
                self._thread = None

    def _adjustment_loop(self):
        """Capacity adjustment loop."""
        while self._running:
            time.sleep(self.adjustment_interval)
            self.adjust_capacity()

    def adjust_capacity(self) -> Tuple[bool, int, int]:
        """Adjust cache capacity based on metrics and prediction."""
        # Collect metrics
        metrics = {}
        for collector in self.metrics_collectors:
            metrics.update(collector.collect())
        self.metrics_history.append(metrics)

        # Predict future demand
        predicted_demand = self.prediction_model.predict(list(self.metrics_history))

        # Calculate new capacity
        current_maxsize = metrics['cache_maxsize']
        new_maxsize = int(predicted_demand * 1.2)  # Add 20% buffer
        new_maxsize = max(self.min_size, min(self.max_size, new_maxsize))

        # Avoid frequent small adjustments
        if abs(new_maxsize - current_maxsize) < current_maxsize * 0.1:
            return False, current_maxsize, current_maxsize

        return True, current_maxsize, new_maxsize


class DynamicCacheMixin:
    """Mixin for dynamic cache capacity adjustment."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._metrics_collector = CacheMetricsCollector(self)
        self._system_collector = SystemMetricsCollector()
        self._prediction_model = ARIMAPredictionModel()
        self._adjustment_engine = CapacityAdjustmentEngine(
            metrics_collectors=[self._metrics_collector, self._system_collector],
            prediction_model=self._prediction_model,
            min_size=10,
            max_size=self.maxsize * 2,
            adjustment_interval=60.0
        )

    def __getitem__(self, key):
        try:
            value = super().__getitem__(key)
            self._metrics_collector.record_hit()
            return value
        except KeyError:
            self._metrics_collector.record_miss()
            return self.__missing__(key)

    def start_dynamic_adjustment(self):
        """Start dynamic capacity adjustment."""
        self._adjustment_engine.start()

    def stop_dynamic_adjustment(self):
        """Stop dynamic capacity adjustment."""
        self._adjustment_engine.stop()

    def get_metrics(self) -> Dict[str, float]:
        """Get current metrics."""
        metrics = self._metrics_collector.collect()
        metrics.update(self._system_collector.collect())
        return metrics


class DynamicLRUCache(DynamicCacheMixin, LRUCache):
    """LRU cache with dynamic capacity adjustment."""
    pass


class DynamicLFUCache(DynamicCacheMixin, LFUCache):
    """LFU cache with dynamic capacity adjustment."""
    pass


class DynamicTTLCache(DynamicCacheMixin, TTLCache):
    """TTL cache with dynamic capacity adjustment."""
    pass
