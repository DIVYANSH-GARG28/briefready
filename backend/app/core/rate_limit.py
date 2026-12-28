import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, status


class InMemoryRateLimiter:
    """
    Sliding-window in-memory rate limiter for local development and single-instance deployments.
    Limitation: Not shared across multiple worker processes or distributed instances;
    use Redis-backed rate limiting for multi-instance production deployments.
    """

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before submitting another request.",
                )
            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = InMemoryRateLimiter()
