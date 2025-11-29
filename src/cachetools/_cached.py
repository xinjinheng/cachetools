"""Function decorator helpers."""

import functools


class _ExceptionCacheInfo(tuple):
    """Exception cache information."""

    __slots__ = ()

    def __new__(cls, hits, misses):
        return tuple.__new__(cls, (hits, misses))

    hits = property(lambda self: self[0])
    misses = property(lambda self: self[1])

    def __repr__(self):
        return "ExceptionCacheInfo(hits=%d, misses=%d)" % self


def _condition_info(func, cache, key, lock, cond, info, exception_cache=None, 
                   cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
                   retry_exceptions=None, retry_backoff=1.0):
    hits = misses = 0
    exception_hits = 0
    exception_misses = 0
    pending = set()
    
    # Import time here to avoid circular imports
    import time

    def wrapper(*args, **kwargs):
        nonlocal hits, misses, exception_hits, exception_misses
        k = key(*args, **kwargs)
        
        with lock:
            cond.wait_for(lambda: k not in pending)
            
            # Check normal cache first
            try:
                result = cache[k]
                hits += 1
                return result
            except KeyError:
                pass
            
            # Check exception cache if enabled
            if exception_cache is not None and k in exception_cache:
                exception_data = exception_cache[k]
                if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                    exception_hits += 1
                    raise exception_data["exception"]
                else:
                    # Exception cache expired
                    del exception_cache[k]
        
        # If we get here, we need to execute the function
        pending.add(k)
        misses += 1
        
        try:
            # Implement retry logic
            last_exception = None
            for attempt in range(retry + 1):
                try:
                    v = func(*args, **kwargs)
                    
                    # If successful, store in normal cache and clear any exception cache
                    with lock:
                        try:
                            cache[k] = v
                        except ValueError:
                            pass  # value too large
                        if exception_cache is not None and k in exception_cache:
                            del exception_cache[k]
                    return v
                except Exception as e:
                    last_exception = e
                    
                    # Check if this exception should be cached
                    if cache_exceptions is not None and isinstance(e, cache_exceptions):
                        with lock:
                            if exception_cache is not None:
                                exception_cache[k] = {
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
            with lock:
                pending.remove(k)
                cond.notify_all()

    def cache_clear():
        nonlocal hits, misses, exception_hits, exception_misses
        with lock:
            cache.clear()
            hits = misses = 0
            exception_hits = 0
            exception_misses = 0
            if exception_cache is not None:
                exception_cache.clear()

    def cache_info():
        with lock:
            return info(hits, misses)

    def exception_cache_info():
        with lock:
            return _ExceptionCacheInfo(exception_hits, exception_misses)

    wrapper.cache_clear = cache_clear
    wrapper.cache_info = cache_info
    wrapper.exception_cache_info = exception_cache_info
    return wrapper


def _locked_info(func, cache, key, lock, info, exception_cache=None, 
                 cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
                 retry_exceptions=None, retry_backoff=1.0):
    hits = misses = 0
    exception_hits = 0
    exception_misses = 0
    
    # Import time here to avoid circular imports
    import time

    def wrapper(*args, **kwargs):
        nonlocal hits, misses, exception_hits, exception_misses
        k = key(*args, **kwargs)
        
        with lock:
            # Check normal cache first
            try:
                result = cache[k]
                hits += 1
                return result
            except KeyError:
                pass
            
            # Check exception cache if enabled
            if exception_cache is not None and k in exception_cache:
                exception_data = exception_cache[k]
                if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                    exception_hits += 1
                    raise exception_data["exception"]
                else:
                    # Exception cache expired
                    del exception_cache[k]
        
        # If we get here, we need to execute the function
        misses += 1
        
        # Implement retry logic
        last_exception = None
        for attempt in range(retry + 1):
            try:
                v = func(*args, **kwargs)
                
                # If successful, store in normal cache and clear any exception cache
                with lock:
                    try:
                        # in case of a race, prefer the item already in the cache
                        return cache.setdefault(k, v)
                    except ValueError:
                        return v  # value too large
            except Exception as e:
                last_exception = e
                
                # Check if this exception should be cached
                if cache_exceptions is not None and isinstance(e, cache_exceptions):
                    with lock:
                        if exception_cache is not None:
                            exception_cache[k] = {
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

    def cache_clear():
        nonlocal hits, misses, exception_hits, exception_misses
        with lock:
            cache.clear()
            hits = misses = 0
            exception_hits = 0
            exception_misses = 0
            if exception_cache is not None:
                exception_cache.clear()

    def cache_info():
        with lock:
            return info(hits, misses)

    def exception_cache_info():
        with lock:
            return _ExceptionCacheInfo(exception_hits, exception_misses)

    wrapper.cache_clear = cache_clear
    wrapper.cache_info = cache_info
    wrapper.exception_cache_info = exception_cache_info
    return wrapper


def _unlocked_info(func, cache, key, info, exception_cache=None, 
                   cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
                   retry_exceptions=None, retry_backoff=1.0):
    hits = misses = 0
    exception_hits = 0
    exception_misses = 0
    
    # Import time here to avoid circular imports
    import time

    def wrapper(*args, **kwargs):
        nonlocal hits, misses, exception_hits, exception_misses
        k = key(*args, **kwargs)
        
        # Check normal cache first
        try:
            result = cache[k]
            hits += 1
            return result
        except KeyError:
            pass
        
        # Check exception cache if enabled
        if exception_cache is not None and k in exception_cache:
            exception_data = exception_cache[k]
            if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                exception_hits += 1
                raise exception_data["exception"]
            else:
                # Exception cache expired
                del exception_cache[k]
        
        # If we get here, we need to execute the function
        misses += 1
        
        # Implement retry logic
        last_exception = None
        for attempt in range(retry + 1):
            try:
                v = func(*args, **kwargs)
                
                # If successful, store in normal cache and clear any exception cache
                try:
                    cache[k] = v
                except ValueError:
                    pass  # value too large
                if exception_cache is not None and k in exception_cache:
                    del exception_cache[k]
                return v
            except Exception as e:
                last_exception = e
                
                # Check if this exception should be cached
                if cache_exceptions is not None and isinstance(e, cache_exceptions):
                    if exception_cache is not None:
                        exception_cache[k] = {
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

    def cache_clear():
        nonlocal hits, misses, exception_hits, exception_misses
        cache.clear()
        hits = misses = 0
        exception_hits = 0
        exception_misses = 0
        if exception_cache is not None:
            exception_cache.clear()

    def cache_info():
        return info(hits, misses)

    def exception_cache_info():
        return _ExceptionCacheInfo(exception_hits, exception_misses)

    wrapper.cache_clear = cache_clear
    wrapper.cache_info = cache_info
    wrapper.exception_cache_info = exception_cache_info
    return wrapper


def _uncached_info(func, info, exception_cache=None):
    misses = 0
    exception_hits = 0
    exception_misses = 0

    def wrapper(*args, **kwargs):
        nonlocal misses, exception_hits, exception_misses
        misses += 1
        return func(*args, **kwargs)

    def cache_clear():
        nonlocal misses, exception_hits, exception_misses
        misses = 0
        exception_hits = 0
        exception_misses = 0
        if exception_cache is not None:
            exception_cache.clear()

    def cache_info():
        return info(0, misses)

    def exception_cache_info():
        return _ExceptionCacheInfo(exception_hits, exception_misses)

    wrapper.cache_clear = cache_clear
    wrapper.cache_info = cache_info
    wrapper.exception_cache_info = exception_cache_info
    return wrapper


def _condition(func, cache, key, lock, cond, exception_cache=None, 
               cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
               retry_exceptions=None, retry_backoff=1.0):
    pending = set()
    
    # Import time here to avoid circular imports
    import time

    def wrapper(*args, **kwargs):
        k = key(*args, **kwargs)
        
        with lock:
            cond.wait_for(lambda: k not in pending)
            
            # Check normal cache first
            try:
                result = cache[k]
                return result
            except KeyError:
                pass
            
            # Check exception cache if enabled
            if exception_cache is not None and k in exception_cache:
                exception_data = exception_cache[k]
                if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                    raise exception_data["exception"]
                else:
                    # Exception cache expired
                    del exception_cache[k]
        
        # If we get here, we need to execute the function
        pending.add(k)
        
        try:
            # Implement retry logic
            last_exception = None
            for attempt in range(retry + 1):
                try:
                    v = func(*args, **kwargs)
                    
                    # If successful, store in normal cache and clear any exception cache
                    with lock:
                        try:
                            cache[k] = v
                        except ValueError:
                            pass  # value too large
                        if exception_cache is not None and k in exception_cache:
                            del exception_cache[k]
                    return v
                except Exception as e:
                    last_exception = e
                    
                    # Check if this exception should be cached
                    if cache_exceptions is not None and isinstance(e, cache_exceptions):
                        with lock:
                            if exception_cache is not None:
                                exception_cache[k] = {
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
            with lock:
                pending.remove(k)
                cond.notify_all()

    def cache_clear():
        with lock:
            cache.clear()
            if exception_cache is not None:
                exception_cache.clear()

    wrapper.cache_clear = cache_clear
    return wrapper


def _locked(func, cache, key, lock, exception_cache=None, 
           cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
           retry_exceptions=None, retry_backoff=1.0):
    
    # Import time here to avoid circular imports
    import time

    def wrapper(*args, **kwargs):
        k = key(*args, **kwargs)
        
        with lock:
            # Check normal cache first
            try:
                return cache[k]
            except KeyError:
                pass
            
            # Check exception cache if enabled
            if exception_cache is not None and k in exception_cache:
                exception_data = exception_cache[k]
                if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                    raise exception_data["exception"]
                else:
                    # Exception cache expired
                    del exception_cache[k]
        
        # If we get here, we need to execute the function
        
        # Implement retry logic
        last_exception = None
        for attempt in range(retry + 1):
            try:
                v = func(*args, **kwargs)
                
                # If successful, store in normal cache and clear any exception cache
                with lock:
                    try:
                        # in case of a race, prefer the item already in the cache
                        return cache.setdefault(k, v)
                    except ValueError:
                        return v  # value too large
            except Exception as e:
                last_exception = e
                
                # Check if this exception should be cached
                if cache_exceptions is not None and isinstance(e, cache_exceptions):
                    with lock:
                        if exception_cache is not None:
                            exception_cache[k] = {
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

    def cache_clear():
        with lock:
            cache.clear()
            if exception_cache is not None:
                exception_cache.clear()

    wrapper.cache_clear = cache_clear
    return wrapper


def _unlocked(func, cache, key, exception_cache=None, 
             cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
             retry_exceptions=None, retry_backoff=1.0):
    
    # Import time here to avoid circular imports
    import time

    def wrapper(*args, **kwargs):
        k = key(*args, **kwargs)
        
        # Check normal cache first
        try:
            return cache[k]
        except KeyError:
            pass
        
        # Check exception cache if enabled
        if exception_cache is not None and k in exception_cache:
            exception_data = exception_cache[k]
            if exception_ttl is None or time.time() < exception_data["timestamp"] + exception_ttl:
                raise exception_data["exception"]
            else:
                # Exception cache expired
                del exception_cache[k]
        
        # If we get here, we need to execute the function
        
        # Implement retry logic
        last_exception = None
        for attempt in range(retry + 1):
            try:
                v = func(*args, **kwargs)
                
                # If successful, store in normal cache and clear any exception cache
                try:
                    cache[k] = v
                except ValueError:
                    pass  # value too large
                if exception_cache is not None and k in exception_cache:
                    del exception_cache[k]
                return v
            except Exception as e:
                last_exception = e
                
                # Check if this exception should be cached
                if cache_exceptions is not None and isinstance(e, cache_exceptions):
                    if exception_cache is not None:
                        exception_cache[k] = {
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

    def cache_clear():
        cache.clear()
        if exception_cache is not None:
            exception_cache.clear()

    wrapper.cache_clear = cache_clear
    return wrapper


def _uncached(func, exception_cache=None):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    def cache_clear():
        if exception_cache is not None:
            exception_cache.clear()

    wrapper.cache_clear = cache_clear
    return wrapper


def _wrapper(func, cache, key, lock=None, cond=None, info=None, 
              cache_exceptions=None, exception_ttl=None, retry=0, retry_delay=0, 
              retry_exceptions=None, retry_backoff=1.0):
    # Create exception cache if needed
    exception_cache = None
    if cache_exceptions or retry > 0:
        exception_cache = {}
    
    if info is not None:
        if cache is None:
            wrapper = _uncached_info(func, info, exception_cache)
        elif cond is not None and lock is not None:
            wrapper = _condition_info(func, cache, key, lock, cond, info, exception_cache, 
                                     cache_exceptions, exception_ttl, retry, retry_delay, 
                                     retry_exceptions, retry_backoff)
        elif cond is not None:
            wrapper = _condition_info(func, cache, key, cond, cond, info, exception_cache, 
                                     cache_exceptions, exception_ttl, retry, retry_delay, 
                                     retry_exceptions, retry_backoff)
        elif lock is not None:
            wrapper = _locked_info(func, cache, key, lock, info, exception_cache, 
                                 cache_exceptions, exception_ttl, retry, retry_delay, 
                                 retry_exceptions, retry_backoff)
        else:
            wrapper = _unlocked_info(func, cache, key, info, exception_cache, 
                                   cache_exceptions, exception_ttl, retry, retry_delay, 
                                   retry_exceptions, retry_backoff)
    else:
        if cache is None:
            wrapper = _uncached(func, exception_cache)
        elif cond is not None and lock is not None:
            wrapper = _condition(func, cache, key, lock, cond, exception_cache, 
                               cache_exceptions, exception_ttl, retry, retry_delay, 
                               retry_exceptions, retry_backoff)
        elif cond is not None:
            wrapper = _condition(func, cache, key, cond, cond, exception_cache, 
                               cache_exceptions, exception_ttl, retry, retry_delay, 
                               retry_exceptions, retry_backoff)
        elif lock is not None:
            wrapper = _locked(func, cache, key, lock, exception_cache, 
                           cache_exceptions, exception_ttl, retry, retry_delay, 
                           retry_exceptions, retry_backoff)
        else:
            wrapper = _unlocked(func, cache, key, exception_cache, 
                             cache_exceptions, exception_ttl, retry, retry_delay, 
                             retry_exceptions, retry_backoff)
        wrapper.cache_info = None

    wrapper.cache = cache
    wrapper.exception_cache = exception_cache
    wrapper.cache_key = key
    wrapper.cache_lock = lock if lock is not None else cond
    wrapper.cache_condition = cond

    return functools.update_wrapper(wrapper, func)
