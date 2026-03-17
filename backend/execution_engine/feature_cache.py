"""
Feature Cache — Thread-safe in-memory cache with hit/miss tracking.
Prevents duplicate computation when multiple models share features.
"""

import threading
from typing import Any, Optional


class FeatureCache:
    """
    Thread-safe in-memory key-value cache for computed feature values.
    Tracks hit/miss statistics for observability.
    """

    def __init__(self):
        self._store: dict[str, Any] = {}
        self._lock = threading.Lock()
        self._hit_count = 0
        self._miss_count = 0
        self._access_log: list[dict] = []

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a cached feature value. Returns None on miss."""
        with self._lock:
            if key in self._store:
                self._hit_count += 1
                self._access_log.append({"key": key, "event": "hit"})
                return self._store[key]
            self._miss_count += 1
            self._access_log.append({"key": key, "event": "miss"})
            return None

    def set(self, key: str, value: Any) -> None:
        """Store a computed feature value in the cache."""
        with self._lock:
            self._store[key] = value

    def has(self, key: str) -> bool:
        """Check if a feature is already cached (without incrementing stats)."""
        with self._lock:
            return key in self._store

    def clear(self) -> None:
        """Clear all cached values and reset statistics."""
        with self._lock:
            self._store.clear()
            self._hit_count = 0
            self._miss_count = 0
            self._access_log.clear()

    @property
    def hit_count(self) -> int:
        return self._hit_count

    @property
    def miss_count(self) -> int:
        return self._miss_count

    @property
    def cache_hit_rate(self) -> float:
        """Returns hit rate as a percentage (0-100)."""
        total = self._hit_count + self._miss_count
        if total == 0:
            return 0.0
        return round((self._hit_count / total) * 100, 1)

    @property
    def cached_keys(self) -> list[str]:
        with self._lock:
            return list(self._store.keys())

    def get_stats(self) -> dict:
        return {
            "hit_count": self._hit_count,
            "miss_count": self._miss_count,
            "cache_hit_rate": self.cache_hit_rate,
            "cached_features": self.cached_keys,
        }


# Global cache instance — shared across all engine executions in a session
global_cache = FeatureCache()
