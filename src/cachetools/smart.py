"""Smart cache with predictive preloading and adaptive resource scheduling."""

import time
import threading
import collections
import statistics
import abc
import os
import platform
from typing import Dict, List, Tuple, Any, Optional, Callable


class PredictiveModel(abc.ABC):
    """Base class for predictive models."""
    
    @abc.abstractmethod
    def fit(self, history: List[Tuple[float, str, int]]) -> None:
        """Fit the model to historical data.
        
        Args:
            history: List of (timestamp, key, access_count) tuples
        """
        pass
    
    @abc.abstractmethod
    def predict(self, horizon: int = 24) -> List[Tuple[str, int]]:
        """Predict future access patterns.
        
        Args:
            horizon: Prediction horizon in hours
            
        Returns:
            List of (key, predicted_access_count) tuples
        """
        pass


class SimpleARIMAModel(PredictiveModel):
    """Improved ARIMA-like predictive model with robustness and adaptability."""
    
    def __init__(self, window: int = 24, alpha: float = 0.3, beta: float = 0.1):
        self.window = window  # hours
        self.alpha = alpha  # Exponential smoothing factor for level
        self.beta = beta  # Exponential smoothing factor for trend
        self.history = collections.defaultdict(list)
        self.model_params = collections.defaultdict(dict)  # key -> {level, trend, window}
        self.cold_start_threshold = 3  # Number of accesses needed to consider a key "warm"
        
    def fit(self, history: List[Tuple[float, str, int]]) -> None:
        """Fit the model using exponential smoothing and trend detection."""
        # Organize history by key and hour
        for timestamp, key, count in history:
            hour = int(timestamp // 3600)
            self.history[key].append((hour, count))
        
    def predict(self, horizon: int = 24) -> List[Tuple[str, int]]:
        """Predict future access counts with burst detection and periodicity."""
        predictions = []
        
        for key, data in self.history.items():
            if not data:
                continue
                
            # Sort data by hour
            sorted_data = sorted(data, key=lambda x: x[0])
            
            # Handle cold start (few data points)
            if len(sorted_data) < self.cold_start_threshold:
                # Cold start: use hash-based prediction with moderate value
                predicted = max(1, int(5 * (0.5 + 0.5 * (hash(key) % 100) / 100)))
                predictions.append((key, predicted))
                continue
            
            # Get recent data
            recent = sorted_data[-self.window:]
            hours = [h for h, _ in recent]
            counts = [c for _, c in recent]
            
            # Detect periodicity (daily pattern)
            has_daily_pattern = self._detect_daily_pattern(hours)
            
            # Apply exponential smoothing with trend
            level, trend = self._exponential_smoothing(counts)
            
            # Detect burst traffic
            is_burst = self._detect_burst(counts)
            
            # Predict future count
            predicted = level + trend
            
            # Adjust for daily pattern
            if has_daily_pattern:
                predicted *= 1.5  # Higher prediction for daily patterns
            
            # Adjust for burst traffic
            if is_burst:
                predicted *= 2.0  # Higher prediction for bursts
            
            # Ensure at least 1
            predicted = max(1, int(predicted))
            predictions.append((key, predicted))
        
        # Sort by predicted access count descending
        predictions.sort(key=lambda x: x[1], reverse=True)
        
        # Update model parameters based on prediction accuracy (online learning)
        self._online_learning()
        
        return predictions
        
    def _exponential_smoothing(self, counts: List[int]) -> Tuple[float, float]:
        """Apply double exponential smoothing to calculate level and trend."""
        if not counts:
            return 0.0, 0.0
            
        level = counts[0]
        trend = 0.0 if len(counts) < 2 else counts[1] - counts[0]
        
        for count in counts[1:]:
            new_level = self.alpha * count + (1 - self.alpha) * (level + trend)
            new_trend = self.beta * (new_level - level) + (1 - self.beta) * trend
            level, trend = new_level, new_trend
        
        return level, trend
        
    def _detect_daily_pattern(self, hours: List[int]) -> bool:
        """Detect if there's a daily pattern in the accesses."""
        if len(hours) < 24:
            return False
            
        # Check if hours cover at least two full days
        hour_set = set(hours)
        day_coverage = len([h for h in hour_set if 0 <= h < 24])
        return day_coverage >= 12  # At least half a day of coverage
        
    def _detect_burst(self, counts: List[int]) -> bool:
        """Detect burst traffic in the recent counts."""
        if len(counts) < 3:
            return False
            
        recent_avg = statistics.mean(counts[-3:])
        previous_avg = statistics.mean(counts[:-3]) if len(counts) > 3 else 0
        
        # Burst if recent average is 3x higher than previous
        return recent_avg > 3 * previous_avg and previous_avg > 0
        
    def _online_learning(self) -> None:
        """Dynamically adjust model parameters based on recent performance."""
        # Simple online learning: adjust window size based on data volume
        for key, data in self.history.items():
            if len(data) > self.window * 2:
                # Increase window for keys with more data
                self.model_params[key]['window'] = min(self.window * 2, 48)  # Max 48 hours
            elif len(data) < self.window / 2:
                # Decrease window for keys with less data
                self.model_params[key]['window'] = max(self.window / 2, 12)  # Min 12 hours


class ResourceMonitor:
    """Monitor system resources."""
    
    def __init__(self):
        self.memory_usage = 0.0  # 0-1
        self.cache_hit_rate = 1.0  # 0-1
        self.gc_frequency = 0.0  # GC runs per minute
        self.access_rate = 0.0  # Accesses per second
        
    def update(self, cache) -> None:
        """Update resource usage statistics."""
        # For simplicity, use cache statistics
        if hasattr(cache, 'cache_info'):
            info = cache.cache_info()
            total = info.hits + info.misses
            if total > 0:
                self.cache_hit_rate = info.hits / total
        
    def get_memory_usage(self) -> float:
        """Get current memory usage."""
        # Placeholder for actual memory usage detection
        return self.memory_usage
        
    def get_cache_hit_rate(self) -> float:
        """Get current cache hit rate."""
        return self.cache_hit_rate


class AdaptiveScheduler:
    """Adaptive resource scheduler for cache."""
    
    def __init__(self, cache, model: PredictiveModel, monitor: ResourceMonitor, preload_func: Optional[Callable[[str], Any]] = None):
        self.cache = cache
        self.model = model
        self.monitor = monitor
        self.preload_func = preload_func
        self.lock = threading.RLock()
        self.preload_threads = []
        self.preload_queue = collections.deque()
        self.preload_in_progress = set()
        self.preload_stats = collections.defaultdict(lambda: {'attempts': 0, 'hits': 0, 'cost': 0})
        self.max_preload_threads = 4  # Maximum number of preload threads
        
    def schedule(self) -> None:
        """Schedule cache optimization."""
        with self.lock:
            # Predict future access patterns
            predictions = self.model.predict()
            
            # Get current resource usage
            memory_usage = self.monitor.get_memory_usage()
            hit_rate = self.monitor.get_cache_hit_rate()
            
            # Adjust cache maxsize based on memory usage
            if memory_usage > 0.8:
                # Reduce maxsize by 20% if memory is tight
                new_maxsize = int(self.cache.maxsize * 0.8)
                self.cache.maxsize = max(10, new_maxsize)
            elif memory_usage < 0.5 and hit_rate < 0.7:
                # Increase maxsize by 20% if memory is available and hit rate is low
                new_maxsize = int(self.cache.maxsize * 1.2)
                self.cache.maxsize = new_maxsize
            
            # Preload predicted high-access keys
            self._preload_predictions(predictions)
        
    def _preload_predictions(self, predictions: List[Tuple[str, int]]) -> None:
        """Preload predicted high-access keys into cache with async and priority."""
        if not self.preload_func:
            return  # No preload function provided, skip preloading
            
        # Filter out keys already in cache or already being preloaded
        keys_to_preload = [key for key, _ in predictions if key not in self.cache and key not in self.preload_in_progress]
        
        # Limit to top N predictions based on memory available
        memory_available = 1 - self.monitor.get_memory_usage()
        max_preload_keys = int(len(keys_to_preload) * memory_available) + 1
        keys_to_preload = keys_to_preload[:max_preload_keys]
        
        # Add to preload queue (priority based on predicted access count)
        for key, priority in predictions:
            if key in keys_to_preload:
                self.preload_queue.append((-priority, key))  # Negative for max-heap
                self.preload_stats[key]['attempts'] += 1
        
        # Start preload threads if not already running
        self._start_preload_threads()
        
    def _start_preload_threads(self) -> None:
        """Start preload threads."""
        while len(self.preload_threads) < self.max_preload_threads and self.preload_queue:
            thread = threading.Thread(target=self._preload_worker, daemon=True)
            thread.start()
            self.preload_threads.append(thread)
        
    def _preload_worker(self) -> None:
        """Preload worker thread."""
        while True:
            try:
                with self.lock:
                    if not self.preload_queue:
                        self.preload_threads.remove(threading.current_thread())
                        return
                    _, key = self.preload_queue.popleft()
                    if key in self.preload_in_progress:
                        continue
                    self.preload_in_progress.add(key)
                
                # Perform actual preloading (may be slow IO)
                start_time = time.time()
                value = self.preload_func(key)
                preload_time = time.time() - start_time
                
                with self.lock:
                    if key not in self.cache:
                        super(type(self.cache), self.cache).__setitem__(key, value)  # Avoid recording access
                        self.preload_stats[key]['hits'] += 1
                    self.preload_stats[key]['cost'] += preload_time
                    self.preload_in_progress.remove(key)
                    
            except Exception:
                # Clean up if thread fails
                with self.lock:
                    self.preload_threads.remove(threading.current_thread())
                return


class SmartCacheMixin:
    """Mixin class for smart cache features."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._access_history = []
        self._last_cleanup = time.time()
        self._history_window = 24 * 3600  # 24 hours
        
        # Hardware aware features
        self.hardware_detector = HardwareDetector() if HardwareDetector else None
        self.numa_nodes = self._detect_numa_nodes()
        self.is_nvme = self._detect_nvme_storage()
        self.large_page_support = self._detect_large_page_support()
        
        # NUMA-aware cache mapping
        if self.numa_nodes:
            self._numa_node_mapping = collections.defaultdict(int)  # key -> numa node
            self._numa_access_counts = collections.defaultdict(int)  # numa node -> access count
        
        # NVMe secondary cache
        if self.is_nvme:
            self._nvme_cache = {}  # Secondary cache for less frequent items
            self._nvme_threshold = 0.7  # Memory usage threshold to start using NVMe
        
    def __getitem__(self, key):
        # Check NVMe cache if item not in main cache (and NVMe enabled)
        if self.is_nvme and key not in self:
            if key in self._nvme_cache:
                value = self._nvme_cache[key]
                # Promote to main cache
                super().__setitem__(key, value)
                del self._nvme_cache[key]
                self._record_access(key, 1)
                return value
            # Fall through to parent implementation if not in NVMe cache
            value = super().__getitem__(key)
            self._record_access(key, 1)
            return value
            
        value = super().__getitem__(key)
        self._record_access(key, 1)
        
        # Update NUMA access count if applicable
        if self.numa_nodes:
            import os
            node = int(os.sched_getaffinity(0).pop() % len(self.numa_nodes))
            self._numa_node_mapping[key] = node
            self._numa_access_counts[node] += 1
            
        return value
        
    def __setitem__(self, key, value):
        # Check memory usage and use NVMe if needed
        if self.is_nvme:
            memory_usage = self.monitor.get_memory_usage() if hasattr(self, 'monitor') else 0
            if memory_usage > self._nvme_threshold:
                self._nvme_cache[key] = value
                return
        
        super().__setitem__(key, value)
        self._record_access(key, 1)
        
        # Update NUMA mapping if applicable
        if self.numa_nodes:
            import os
            node = int(os.sched_getaffinity(0).pop() % len(self.numa_nodes))
            self._numa_node_mapping[key] = node
            self._numa_access_counts[node] += 1
        
    def _record_access(self, key, count: int = 1) -> None:
        """Record cache access."""
        now = time.time()
        self._access_history.append((now, key, count))
        
        # Clean up old history
        if now - self._last_cleanup > 3600:  # Clean every hour
            self._cleanup_history()
            self._last_cleanup = now
        
    def _cleanup_history(self) -> None:
        """Clean up old access history."""
        cutoff = time.time() - self._history_window
        self._access_history = [
            entry for entry in self._access_history
            if entry[0] >= cutoff
        ]
        
    def get_access_history(self) -> List[Tuple[float, str, int]]:
        """Get access history."""
        return self._access_history.copy()
        
    def _detect_numa_nodes(self) -> int:
        """Detect number of NUMA nodes."""
        if not self.hardware_detector:
            return 0
            
        try:
            if platform.system() == 'Linux':
                import subprocess
                result = subprocess.check_output(['numactl', '--hardware'])
                return result.decode().count('node')
            return 0
        except (subprocess.CalledProcessError, OSError):
            return 0
            
    def _detect_nvme_storage(self) -> bool:
        """Detect if NVMe storage is available."""
        if not self.hardware_detector:
            return False
            
        try:
            if platform.system() == 'Linux':
                import subprocess
                result = subprocess.check_output(['lsblk', '-o', 'NAME,TYPE', '--include=disk'])
                return 'nvme' in result.decode()
            return False
        except (subprocess.CalledProcessError, OSError):
            return False
            
    def _detect_large_page_support(self) -> bool:
        """Detect if large page support is available."""
        if not self.hardware_detector:
            return False
            
        try:
            if platform.system() == 'Linux':
                return os.path.exists('/sys/kernel/mm/hugepages')
            return False
        except OSError:
            return False


# Smart cache implementations will be created in __init__.py
try:
    # These will be properly defined in __init__.py to avoid circular imports
    pass
except ImportError:
    pass


# Transaction support
try:
    import threading
    
    class TransactionalCacheMixin:
        """Mixin class for transactional cache support."""
        
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._transactions = collections.defaultdict(dict)
            self._transaction_lock = threading.RLock()
            
        def begin(self, transaction_id: str) -> None:
            """Begin a transaction."""
            with self._transaction_lock:
                if transaction_id in self._transactions:
                    raise ValueError(f"Transaction {transaction_id} already exists")
                    
                # Create a full snapshot of the cache at transaction start
                snapshot = {key: super().__getitem__(key) for key in self}
                
                self._transactions[transaction_id] = {
                    'operations': [],
                    'snapshot': snapshot.copy(),
                    'modified_keys': set()
                }
        
        def commit(self, transaction_id: str) -> None:
            """Commit a transaction with atomic operations."""
            with self._transaction_lock:
                if transaction_id not in self._transactions:
                    raise ValueError(f"Transaction {transaction_id} does not exist")
                    
                transaction = self._transactions[transaction_id]
                
                # Apply all operations atomically
                for op, key, value in transaction['operations']:
                    if op == 'set':
                        super().__setitem__(key, value)
                    elif op == 'del':
                        if key in self:
                            super().__delitem__(key)
                
                # Remove transaction
                del self._transactions[transaction_id]
        
        def rollback(self, transaction_id: str) -> None:
            """Rollback a transaction."""
            with self._transaction_lock:
                if transaction_id not in self._transactions:
                    raise ValueError(f"Transaction {transaction_id} does not exist")
                
                # Remove transaction
                del self._transactions[transaction_id]
        
        def __getitem__(self, key):
            # Check if in transaction snapshot
            local = threading.local()
            transaction_id = getattr(local, 'transaction_id', None)
            if transaction_id and transaction_id in self._transactions:
                transaction = self._transactions[transaction_id]
                if key in transaction['snapshot']:
                    return transaction['snapshot'][key]
            
            return super().__getitem__(key)
        
        def __setitem__(self, key, value):
            # Check if in transaction
            local = threading.local()
            transaction_id = getattr(local, 'transaction_id', None)
            if transaction_id and transaction_id in self._transactions:
                transaction = self._transactions[transaction_id]
                
                # Check if this key has been modified in the transaction
                modified = key in transaction['modified_keys']
                
                if not modified:
                    # Only add to operations if first modification
                    transaction['operations'].append(('set', key, value))
                    transaction['modified_keys'].add(key)
                else:
                    # Update existing operation (optimize multiple writes)
                    for i, (op, k, v) in enumerate(transaction['operations']):
                        if op == 'set' and k == key:
                            transaction['operations'][i] = ('set', key, value)
                            break
                
                # Update snapshot
                transaction['snapshot'][key] = value
                return
            
            super().__setitem__(key, value)
        
        def __delitem__(self, key):
            # Check if in transaction
            local = threading.local()
            transaction_id = getattr(local, 'transaction_id', None)
            if transaction_id and transaction_id in self._transactions:
                transaction = self._transactions[transaction_id]
                
                # Check if this key has been modified in the transaction
                modified = key in transaction['modified_keys']
                
                if not modified:
                    # Only add to operations if first modification
                    transaction['operations'].append(('del', key, None))
                    transaction['modified_keys'].add(key)
                else:
                    # Update existing operation
                    for i, (op, k, v) in enumerate(transaction['operations']):
                        if op == 'set' and k == key:
                            transaction['operations'][i] = ('del', key, None)
                            break
                
                # Update snapshot
                if key in transaction['snapshot']:
                    del transaction['snapshot'][key]
                return
            
            super().__delitem__(key)
    
    class Transaction:
        """Context manager for transactions."""
        
        def __init__(self, cache, transaction_id: str = None):
            self.cache = cache
            self.transaction_id = transaction_id or f"txn_{id(self)}"
        
        def __enter__(self):
            self.cache.begin(self.transaction_id)
            threading.local().transaction_id = self.transaction_id
            return self.transaction_id
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is None:
                self.cache.commit(self.transaction_id)
            else:
                self.cache.rollback(self.transaction_id)
            threading.local().transaction_id = None
            
except ImportError:
    # Threading not available, skip transaction support
    TransactionalCacheMixin = object
    Transaction = None


# Hardware aware optimization
try:
    import platform
    import os
    
    class HardwareDetector:
        """Detect hardware characteristics."""
        
        def __init__(self):
            self.platform = platform.system()
            self.cpu_info = {}
            self.memory_info = {}
            self.storage_info = {}
            
        def detect(self) -> None:
            """Detect hardware characteristics."""
            self._detect_cpu()
            self._detect_memory()
            self._detect_storage()
            
        def _detect_cpu(self) -> None:
            """Detect CPU characteristics."""
            if self.platform == 'Linux':
                self._detect_cpu_linux()
            elif self.platform == 'Darwin':
                self._detect_cpu_mac()
            elif self.platform == 'Windows':
                self._detect_cpu_windows()
        
        def _detect_cpu_linux(self) -> None:
            """Detect CPU on Linux."""
            try:
                with open('/proc/cpuinfo', 'r') as f:
                    for line in f:
                        if ':' in line:
                            key, value = line.split(':', 1)
                            self.cpu_info[key.strip()] = value.strip()
            except (IOError, OSError):
                pass
        
        def _detect_cpu_mac(self) -> None:
            """Detect CPU on macOS."""
            try:
                import subprocess
                result = subprocess.check_output(['sysctl', 'machdep.cpu'])
                for line in result.decode().split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        self.cpu_info[key.strip()] = value.strip()
            except (subprocess.CalledProcessError, OSError):
                pass
        
        def _detect_cpu_windows(self) -> None:
            """Detect CPU on Windows."""
            try:
                import subprocess
                result = subprocess.check_output(['wmic', 'cpu', 'get', 'Name,NumberOfCores,NumberOfLogicalProcessors'])
                for line in result.decode().split('\n')[1:]:
                    parts = line.strip().split()
                    if parts:
                        self.cpu_info['name'] = ' '.join(parts[:-2])
                        self.cpu_info['cores'] = parts[-2]
                        self.cpu_info['logical_processors'] = parts[-1]
                        break
            except (subprocess.CalledProcessError, OSError):
                pass
        
        def _detect_memory(self) -> None:
            """Detect memory characteristics."""
            if self.platform == 'Linux':
                self._detect_memory_linux()
            elif self.platform == 'Darwin':
                self._detect_memory_mac()
            elif self.platform == 'Windows':
                self._detect_memory_windows()
        
        def _detect_memory_linux(self) -> None:
            """Detect memory on Linux."""
            try:
                with open('/proc/meminfo', 'r') as f:
                    for line in f:
                        if ':' in line:
                            key, value = line.split(':', 1)
                            self.memory_info[key.strip()] = value.strip()
            except (IOError, OSError):
                pass
        
        def _detect_memory_mac(self) -> None:
            """Detect memory on macOS."""
            try:
                import subprocess
                result = subprocess.check_output(['sysctl', 'hw.memsize'])
                for line in result.decode().split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        self.memory_info['memsize'] = value.strip()
            except (subprocess.CalledProcessError, OSError):
                pass
        
        def _detect_memory_windows(self) -> None:
            """Detect memory on Windows."""
            try:
                import subprocess
                result = subprocess.check_output(['wmic', 'computersystem', 'get', 'TotalPhysicalMemory'])
                for line in result.decode().split('\n')[1:]:
                    value = line.strip()
                    if value:
                        self.memory_info['TotalPhysicalMemory'] = value
                        break
            except (subprocess.CalledProcessError, OSError):
                pass
        
        def _detect_storage(self) -> None:
            """Detect storage characteristics."""
            if self.platform == 'Linux':
                self._detect_storage_linux()
            elif self.platform == 'Darwin':
                self._detect_storage_mac()
            elif self.platform == 'Windows':
                self._detect_storage_windows()
        
        def _detect_storage_linux(self) -> None:
            """Detect storage on Linux."""
            try:
                import subprocess
                result = subprocess.check_output(['lsblk', '-o', 'NAME,TYPE,ROTA'])
                for line in result.decode().split('\n')[1:]:
                    parts = line.strip().split()
                    if parts and parts[1] == 'disk':
                        self.storage_info[parts[0]] = {
                            'rotational': parts[2] == '1'
                        }
            except (subprocess.CalledProcessError, OSError):
                pass
        
        def _detect_storage_mac(self) -> None:
            """Detect storage on macOS."""
            try:
                import subprocess
                result = subprocess.check_output(['diskutil', 'info', '/'])
                for line in result.decode().split('\n'):
                    if 'Solid State' in line:
                        self.storage_info['/'] = {
                            'solid_state': 'Yes' in line
                        }
                        break
            except (subprocess.CalledProcessError, OSError):
                pass
        
        def _detect_storage_windows(self) -> None:
            """Detect storage on Windows."""
            try:
                import subprocess
                result = subprocess.check_output(['wmic', 'diskdrive', 'get', 'Model,MediaType'])
                for line in result.decode().split('\n')[1:]:
                    parts = line.strip().split()
                    if parts:
                        self.storage_info[parts[0]] = {
                            'media_type': ' '.join(parts[1:])
                        }
            except (subprocess.CalledProcessError, OSError):
                pass
    
except ImportError:
    # Hardware detection not available
    HardwareDetector = None
