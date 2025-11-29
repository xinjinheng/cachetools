"""`functools.lru_cache` compatible memoizing function decorators."""

__all__ = ("fifo_cache", "lfu_cache", "lru_cache", "rr_cache", "ttl_cache")

import functools
import math
import random
import time
from threading import Condition

from . import FIFOCache, LFUCache, LRUCache, RRCache, TTLCache
from . import cached
from . import keys


class _UnboundTTLCache(TTLCache):
    def __init__(self, ttl, timer):
        TTLCache.__init__(self, math.inf, ttl, timer)

    @property
    def maxsize(self):
        return None


def _cache(cache, maxsize, typed, cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, retry_exceptions=None, retry_backoff=1.0):
    def decorator(func):
        key = keys.typedkey if typed else keys.hashkey
        wrapper = cached(cache=cache, key=key, condition=Condition(), info=True, 
                        cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, 
                        retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, 
                        retry_backoff=retry_backoff)(func)
        wrapper.cache_parameters = lambda: {"maxsize": maxsize, "typed": typed}
        return wrapper

    return decorator


def fifo_cache(maxsize=128, typed=False, cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, retry_exceptions=None, retry_backoff=1.0):
    """Decorator to wrap a function with a memoizing callable that saves
    up to `maxsize` results based on a First In First Out (FIFO)
    algorithm.

    """
    if maxsize is None:
        return _cache({}, None, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)
    elif callable(maxsize):
        return _cache(FIFOCache(128), 128, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)(maxsize)
    else:
        return _cache(FIFOCache(maxsize), maxsize, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)


def lfu_cache(maxsize=128, typed=False, cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, retry_exceptions=None, retry_backoff=1.0):
    """Decorator to wrap a function with a memoizing callable that saves
    up to `maxsize` results based on a Least Frequently Used (LFU)
    algorithm.

    """
    if maxsize is None:
        return _cache({}, None, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)
    elif callable(maxsize):
        return _cache(LFUCache(128), 128, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)(maxsize)
    else:
        return _cache(LFUCache(maxsize), maxsize, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)


def lru_cache(maxsize=128, typed=False, cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, retry_exceptions=None, retry_backoff=1.0):
    """Decorator to wrap a function with a memoizing callable that saves
    up to `maxsize` results based on a Least Recently Used (LRU)
    algorithm.

    """
    if maxsize is None:
        return _cache({}, None, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)
    elif callable(maxsize):
        return _cache(LRUCache(128), 128, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)(maxsize)
    else:
        return _cache(LRUCache(maxsize), maxsize, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)


def rr_cache(maxsize=128, choice=random.choice, typed=False, cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, retry_exceptions=None, retry_backoff=1.0):
    """Decorator to wrap a function with a memoizing callable that saves
    up to `maxsize` results based on a Random Replacement (RR)
    algorithm.

    """
    if maxsize is None:
        return _cache({}, None, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)
    elif callable(maxsize):
        return _cache(RRCache(128, choice), 128, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)(maxsize)
    else:
        return _cache(RRCache(maxsize, choice), maxsize, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)


def ttl_cache(maxsize=128, ttl=600, timer=time.monotonic, typed=False, cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, retry_exceptions=None, retry_backoff=1.0):
    """Decorator to wrap a function with a memoizing callable that saves
    up to `maxsize` results based on a Least Recently Used (LRU)
    algorithm with a per-item time-to-live (TTL) value.

    """
    if maxsize is None:
        return _cache(_UnboundTTLCache(ttl, timer), None, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)
    elif callable(maxsize):
        return _cache(TTLCache(128, ttl, timer), 128, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)(maxsize)
    else:
        return _cache(TTLCache(maxsize, ttl, timer), maxsize, typed, cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, retry_backoff=retry_backoff)
