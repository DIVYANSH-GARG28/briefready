import hashlib
import time
from threading import Lock
from typing import Optional
from fastapi import HTTPException, status
from app.schemas.analysis import AnalysisResponse


class InMemoryIdempotencyStore:
    """
    In-memory TTL cache for idempotency_key deduplication.
    - Rejects reuse of the same key with a different request body (409 Conflict).
    - Never caches failed requests.
    - Cleans up expired entries on access.
    """

    def __init__(self, ttl_seconds: int = 300) -> None:
        self._ttl = ttl_seconds
        self._store: dict[str, tuple[float, str, AnalysisResponse]] = {}
        self._lock = Lock()

    @staticmethod
    def _hash_body(source_text: str) -> str:
        return hashlib.sha256(source_text.encode("utf-8")).hexdigest()

    def get(self, key: str, source_text: str) -> Optional[AnalysisResponse]:
        now = time.monotonic()
        body_hash = self._hash_body(source_text)
        with self._lock:
            expired = [k for k, (exp, _, _) in self._store.items() if now > exp]
            for k in expired:
                del self._store[k]

            entry = self._store.get(key)
            if not entry:
                return None
            _, stored_hash, response = entry
            if stored_hash != body_hash:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Idempotency key already used with a different request body.",
                )
            return response

    def set(self, key: str, source_text: str, response: AnalysisResponse) -> None:
        body_hash = self._hash_body(source_text)
        with self._lock:
            self._store[key] = (time.monotonic() + self._ttl, body_hash, response)

    def reset(self) -> None:
        with self._lock:
            self._store.clear()


idempotency_store = InMemoryIdempotencyStore()
