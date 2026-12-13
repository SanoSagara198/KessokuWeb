"""Process-wide LRU for public artwork. User data must never be cached here."""
from collections import OrderedDict
from functools import wraps
from sys import getsizeof
from threading import RLock

_BUDGET = 24 * 1024 * 1024
_entries = OrderedDict()
_used = 0
_lock = RLock()


def cache_art(loader):
    """Bound retained data URI bytes across games, including file-version changes."""
    @wraps(loader)
    def read(*args, **kwargs):
        global _used
        key = (loader.__module__, loader.__name__, args, tuple(sorted(kwargs.items())))
        with _lock:
            if key in _entries:
                _entries.move_to_end(key)
                return _entries[key]

        # Decode outside the lock so a large image cannot block other sessions.
        value = loader(*args, **kwargs)
        size = getsizeof(value)
        if not value or size > _BUDGET:
            return value
        with _lock:
            if key in _entries:
                return _entries[key]
            while _used + size > _BUDGET or len(_entries) >= 1024:
                _used -= getsizeof(_entries.popitem(last=False)[1])
            _entries[key] = value
            _used += size
        return value

    return read
