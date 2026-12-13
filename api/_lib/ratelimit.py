"""Small in-memory rate limiter (sliding window).

Good for a single server process, which is how the app runs on Railway. If
you ever run several replicas, each one counts separately; move this to
Postgres or Redis then.
"""
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

_lock = threading.Lock()
_hits: dict[str, deque] = defaultdict(deque)
_last_sweep = time.monotonic()


def _sweep(now: float) -> None:
    """Drop keys that have been idle for an hour so memory doesn't grow forever."""
    global _last_sweep
    if now - _last_sweep < 300:
        return
    _last_sweep = now
    for key in [k for k, q in _hits.items() if not q or now - q[-1] > 3600]:
        del _hits[key]


def limit(key: str, max_hits: int, window_seconds: int, message: str = "Too many attempts. Please wait a few minutes and try again.") -> None:
    """Allow at most `max_hits` calls per `window_seconds` for `key`, else raise 429."""
    now = time.monotonic()
    with _lock:
        _sweep(now)
        q = _hits[key]
        while q and now - q[0] >= window_seconds:
            q.popleft()
        if len(q) >= max_hits:
            retry_after = int(window_seconds - (now - q[0])) + 1
            raise HTTPException(status_code=429, detail=message, headers={"Retry-After": str(retry_after)})
        q.append(now)


def client_ip(request: Request) -> str:
    # uvicorn runs with --proxy-headers, so this is the visitor's address.
    return request.client.host if request.client else "unknown"


def reset() -> None:
    """For tests."""
    with _lock:
        _hits.clear()
