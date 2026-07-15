"""Simple in-memory sliding-window rate limiter for auth-sensitive endpoints.

State is per-process: with multiple workers each worker keeps its own counters,
so real limits are (workers x max_attempts). Good enough as a brute-force brake;
swap for a Redis-backed limiter if the app is scaled horizontally.
"""
import time
import threading
from collections import defaultdict, deque

from fastapi import HTTPException, status

_lock = threading.Lock()
_attempts: dict = defaultdict(deque)

def check_rate_limit(key: str, max_attempts: int, window_seconds: int) -> None:
    """Record an attempt for `key` and raise 429 if the window is exhausted."""
    now = time.monotonic()
    with _lock:
        attempts = _attempts[key]
        while attempts and now - attempts[0] > window_seconds:
            attempts.popleft()
        if len(attempts) >= max_attempts:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Please wait a few minutes and try again.",
            )
        attempts.append(now)

def reset() -> None:
    """Clear all counters (used by tests)."""
    with _lock:
        _attempts.clear()
