"""Method decorator helpers."""

import functools
import weakref


def warn_cache_none():
    from warnings import warn

    warn(
        "returning `None` from `cache(self)` is deprecated",
        DeprecationWarning,
        stacklevel=3,
    )


def _condition(method, cache, key, lock, cond, 
               cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
               retry_exceptions=None, retry_backoff=1.0):
    
    # Import time here to avoid circular imports
    import time

    # Track exception cache per instance
    exception_cache = weakref.WeakKeyDictionary()
    pending = weakref.WeakKeyDictionary()

    def wrapper(self, *args, **kwargs):
        c = cache(self)
        if c is None:
            warn_cache_none()
            return method(self, *args, **kwargs)
        
        # Get exception cache for this instance
        ec = exception_cache.setdefault(self, {})
        k = key(self, *args, **kwargs)
        
        with lock(self):
            p = pending.setdefault(self, set())
            cond(self).wait_for(lambda: k not in p)
            
            # Check normal cache first
            try:
                return c[k]
            except KeyError:
                pass
            
            # Check exception cache if enabled
            if cache_exceptions is not None and k in ec:
                exception_data = ec[k]
                if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                    raise exception_data["exception"]
                else:
                    # Exception cache expired
                    del ec[k]
            
            # Add to pending to prevent duplicate execution
            p.add(k)
        
        try:
            # Implement retry logic
            last_exception = None
            for attempt in range(retry + 1):
                try:
                    v = method(self, *args, **kwargs)
                    
                    # If successful, store in normal cache and clear any exception cache
                    with lock(self):
                        try:
                            c[k] = v
                        except ValueError:
                            pass  # value too large
                        if k in ec:
                            del ec[k]
                    return v
                except Exception as e:
                    last_exception = e
                    
                    # Check if this exception should be cached
                    if cache_exceptions is not None and isinstance(e, cache_exceptions):
                        with lock(self):
                            ec[k] = {
                                "exception": e,
                                "timestamp": time.time()
                            }
                    
                    # Check if this exception should trigger a retry
                    if attempt < retry and (retry_exceptions is None or isinstance(e, retry_exceptions)):
                        # Calculate backoff delay
                        delay = retry_delay * (retry_backoff ** attempt)
                        time.sleep(delay)
                    else:
                        # No more retries, re-raise the exception
                        raise
        finally:
            with lock(self):
                pending[self].remove(k)
                cond(self).notify_all()

    def cache_clear(self):
        c = cache(self)
        if c is not None:
            with lock(self):
                c.clear()
                # Clear exception cache for this instance
                if self in exception_cache:
                    exception_cache[self].clear()
                # Clear exception cache for this instance
                if self in exception_cache:
                    exception_cache[self].clear()

    wrapper.cache_clear = cache_clear
    return wrapper


def _locked(method, cache, key, lock, 
             cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
             retry_exceptions=None, retry_backoff=1.0):
    
    # Import time here to avoid circular imports
    import time

    # Track exception cache per instance
    exception_cache = weakref.WeakKeyDictionary()
    def wrapper(self, *args, **kwargs):
        c = cache(self)
        if c is None:
            warn_cache_none()
            return method(self, *args, **kwargs)
        
        # Get exception cache for this instance
        ec = exception_cache.setdefault(self, {})
        k = key(self, *args, **kwargs)
        
        with lock(self):
            # Check normal cache first
            try:
                return c[k]
            except KeyError:
                pass
            
            # Check exception cache if enabled
            if cache_exceptions is not None and k in ec:
                exception_data = ec[k]
                if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                    raise exception_data["exception"]
                else:
                    # Exception cache expired
                    del ec[k]
        
        try:
            # Implement retry logic
            last_exception = None
            for attempt in range(retry + 1):
                try:
                    v = method(self, *args, **kwargs)
                    
                    # If successful, store in normal cache and clear any exception cache
                    with lock(self):
                        try:
                            return c.setdefault(k, v)
                        except ValueError:
                            return v  # value too large
                except Exception as e:
                    last_exception = e
                    
                    # Check if this exception should be cached
                    if cache_exceptions is not None and isinstance(e, cache_exceptions):
                        with lock(self):
                            ec[k] = {
                                "exception": e,
                                "timestamp": time.time()
                            }
                    
                    # Check if this exception should trigger a retry
                    if attempt < retry and (retry_exceptions is None or isinstance(e, retry_exceptions)):
                        # Calculate backoff delay
                        delay = retry_delay * (retry_backoff ** attempt)
                        time.sleep(delay)
                    else:
                        # No more retries, re-raise the exception
                        raise

    def cache_clear(self):
        c = cache(self)
        if c is not None:
            with lock(self):
                c.clear()

    wrapper.cache_clear = cache_clear
    return wrapper


def _unlocked(method, cache, key, 
               cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
               retry_exceptions=None, retry_backoff=1.0):
    
    # Import time here to avoid circular imports
    import time

    # Track exception cache per instance
    exception_cache = weakref.WeakKeyDictionary()
    def wrapper(self, *args, **kwargs):
        c = cache(self)
        if c is None:
            warn_cache_none()
            return method(self, *args, **kwargs)
        
        # Get exception cache for this instance
        ec = exception_cache.setdefault(self, {})
        k = key(self, *args, **kwargs)
        
        # Check normal cache first
        try:
            return c[k]
        except KeyError:
            pass
        
        # Check exception cache if enabled
        if cache_exceptions is not None and k in ec:
            exception_data = ec[k]
            if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                raise exception_data["exception"]
            else:
                # Exception cache expired
                del ec[k]
        
        try:
            # Implement retry logic
            last_exception = None
            for attempt in range(retry + 1):
                try:
                    v = method(self, *args, **kwargs)
                    
                    # If successful, store in normal cache and clear any exception cache
                    try:
                        c[k] = v
                    except ValueError:
                        pass  # value too large
                    if k in ec:
                        del ec[k]
                    return v
                except Exception as e:
                    last_exception = e
                    
                    # Check if this exception should be cached
                    if cache_exceptions is not None and isinstance(e, cache_exceptions):
                        ec[k] = {
                            "exception": e,
                            "timestamp": time.time()
                        }
                    
                    # Check if this exception should trigger a retry
                    if attempt < retry and (retry_exceptions is None or isinstance(e, retry_exceptions)):
                        # Calculate backoff delay
                        delay = retry_delay * (retry_backoff ** attempt)
                        time.sleep(delay)
                    else:
                        # No more retries, re-raise the exception
                        raise

    def cache_clear(self):
        c = cache(self)
        if c is not None:
            c.clear()
            # Clear exception cache for this instance
            if self in exception_cache:
                exception_cache[self].clear()

    wrapper.cache_clear = cache_clear
    return wrapper


def _wrapper(method, cache, key, lock=None, cond=None, 
            cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
            retry_exceptions=None, retry_backoff=1.0):
    if cond is not None and lock is not None:
        wrapper = _condition(method, cache, key, lock, cond, 
                            cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, 
                            retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, 
                            retry_backoff=retry_backoff)
    elif cond is not None:
        wrapper = _condition(method, cache, key, cond, cond, 
                            cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, 
                            retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, 
                            retry_backoff=retry_backoff)
    elif lock is not None:
        wrapper = _locked(method, cache, key, lock, 
                        cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, 
                        retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, 
                        retry_backoff=retry_backoff)
    else:
        wrapper = _unlocked(method, cache, key, 
                          cache_exceptions=cache_exceptions, exception_ttl=exception_ttl, 
                          retry=retry, retry_delay=retry_delay, retry_exceptions=retry_exceptions, 
                          retry_backoff=retry_backoff)

    wrapper.cache = cache
    wrapper.cache_key = key
    wrapper.cache_lock = lock if lock is not None else cond
    wrapper.cache_condition = cond

    return functools.update_wrapper(wrapper, method)
