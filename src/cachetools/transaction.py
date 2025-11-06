"""Transactional cache operations module."""

import abc
import collections
import threading
import time
import pickle
from typing import Any, Dict, List, Optional, Set, Tuple


class TransactionLog(metaclass=abc.ABCMeta):
    """Abstract base class for transaction logs."""

    @abc.abstractmethod
    def write(self, transaction_id: str, operation: str, key: Any, value: Any = None):
        """Write a log entry."""
        pass

    @abc.abstractmethod
    def read(self, transaction_id: str) -> List[Tuple[str, Any, Any]]:
        """Read all log entries for a transaction."""
        pass

    @abc.abstractmethod
    def delete(self, transaction_id: str):
        """Delete all log entries for a transaction."""
        pass

    @abc.abstractmethod
    def get_uncommitted(self) -> List[str]:
        """Get all uncommitted transaction IDs."""
        pass


class MemoryTransactionLog(TransactionLog):
    """In-memory transaction log."""

    def __init__(self):
        self._logs = collections.defaultdict(list)
        self._uncommitted = set()
        self._lock = threading.Lock()

    def write(self, transaction_id: str, operation: str, key: Any, value: Any = None):
        """Write a log entry."""
        with self._lock:
            self._logs[transaction_id].append((operation, key, value))
            if transaction_id not in self._uncommitted:
                self._uncommitted.add(transaction_id)

    def read(self, transaction_id: str) -> List[Tuple[str, Any, Any]]:
        """Read all log entries for a transaction."""
        with self._lock:
            return self._logs.get(transaction_id, [])

    def delete(self, transaction_id: str):
        """Delete all log entries for a transaction."""
        with self._lock:
            del self._logs[transaction_id]
            self._uncommitted.discard(transaction_id)

    def get_uncommitted(self) -> List[str]:
        """Get all uncommitted transaction IDs."""
        with self._lock:
            return list(self._uncommitted)


class DiskTransactionLog(TransactionLog):
    """Disk-based transaction log."""

    def __init__(self, filename: str = "transaction.log"):
        self._filename = filename
        self._logs = collections.defaultdict(list)
        self._uncommitted = set()
        self._lock = threading.Lock()
        self._load()

    def _load(self):
        """Load logs from disk."""
        try:
            with open(self._filename, "rb") as f:
                data = pickle.load(f)
                self._logs = collections.defaultdict(list, data.get("logs", {}))
                self._uncommitted = set(data.get("uncommitted", []))
        except (FileNotFoundError, EOFError):
            pass

    def _save(self):
        """Save logs to disk."""
        with open(self._filename, "wb") as f:
            pickle.dump({
                "logs": dict(self._logs),
                "uncommitted": list(self._uncommitted)
            }, f)

    def write(self, transaction_id: str, operation: str, key: Any, value: Any = None):
        """Write a log entry."""
        with self._lock:
            self._logs[transaction_id].append((operation, key, value))
            if transaction_id not in self._uncommitted:
                self._uncommitted.add(transaction_id)
            self._save()

    def read(self, transaction_id: str) -> List[Tuple[str, Any, Any]]:
        """Read all log entries for a transaction."""
        with self._lock:
            return self._logs.get(transaction_id, [])

    def delete(self, transaction_id: str):
        """Delete all log entries for a transaction."""
        with self._lock:
            del self._logs[transaction_id]
            self._uncommitted.discard(transaction_id)
            self._save()

    def get_uncommitted(self) -> List[str]:
        """Get all uncommitted transaction IDs."""
        with self._lock:
            return list(self._uncommitted)


class IsolationLevel:
    """Isolation levels."""
    READ_UNCOMMITTED = "read_uncommitted"
    READ_COMMITTED = "read_committed"
    REPEATABLE_READ = "repeatable_read"
    SERIALIZABLE = "serializable"


class Transaction:
    """Transaction object."""

    def __init__(self, transaction_id: str, cache, log: TransactionLog, isolation_level: str = IsolationLevel.READ_COMMITTED):
        self.transaction_id = transaction_id
        self.cache = cache
        self.log = log
        self.isolation_level = isolation_level
        self._version = time.time()
        self._dirty = False

    def __enter__(self):
        """Enter transaction context."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit transaction context."""
        if exc_type is None:
            self.commit()
        else:
            self.rollback()

    def set(self, key: Any, value: Any):
        """Set a key-value pair in the transaction."""
        self.log.write(self.transaction_id, "set", key, value)
        self._dirty = True

    def delete(self, key: Any):
        """Delete a key from the transaction."""
        self.log.write(self.transaction_id, "delete", key)
        self._dirty = True

    def get(self, key: Any, default: Any = None) -> Any:
        """Get a value from the transaction."""
        # Check transaction logs first for uncommitted changes
        logs = self.log.read(self.transaction_id)
        for operation, k, value in reversed(logs):
            if k == key:
                if operation == "set":
                    return value
                elif operation == "delete":
                    return default
        # Read from cache according to isolation level
        return self.cache.get(key, default)

    def commit(self):
        """Commit the transaction."""
        if not self._dirty:
            return
        logs = self.log.read(self.transaction_id)
        with self.cache._transaction_lock:
            for operation, key, value in logs:
                if operation == "set":
                    self.cache[key] = value
                elif operation == "delete":
                    if key in self.cache:
                        del self.cache[key]
        self.log.delete(self.transaction_id)
        self._dirty = False

    def rollback(self):
        """Rollback the transaction."""
        self.log.delete(self.transaction_id)
        self._dirty = False


class TransactionalCacheMixin:
    """Mixin for transactional cache operations."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._transaction_lock = threading.RLock()
        self._transaction_log = MemoryTransactionLog()
        self._transaction_counter = 0
        self._transaction_lock_counter = threading.Lock()

    def begin_transaction(self, isolation_level: str = IsolationLevel.READ_COMMITTED) -> Transaction:
        """Begin a new transaction."""
        with self._transaction_lock_counter:
            transaction_id = f"txn_{self._transaction_counter}_{time.time()}"
            self._transaction_counter += 1
        return Transaction(transaction_id, self, self._transaction_log, isolation_level)

    def recover(self):
        """Recover uncommitted transactions."""
        uncommitted = self._transaction_log.get_uncommitted()
        for txn_id in uncommitted:
            self._transaction_log.delete(txn_id)


class TransactionalLRUCache(TransactionalCacheMixin, LRUCache):
    """LRU cache with transaction support."""
    pass


class TransactionalLFUCache(TransactionalCacheMixin, LFUCache):
    """LFU cache with transaction support."""
    pass


class TransactionalTTLCache(TransactionalCacheMixin, TTLCache):
    """TTL cache with transaction support."""
    pass
