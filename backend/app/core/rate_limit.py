"""Small bounded in-process sliding-window limits for the single-process local MVP."""
from collections import OrderedDict, deque
from collections.abc import Callable, Iterable
import hashlib
import hmac
import math
import secrets
import threading
import time


class SlidingWindowRateLimiter:
    def __init__(
        self,
        *,
        max_attempts: int,
        window_seconds: int,
        max_keys: int = 8192,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._clock = clock
        self._secret = secrets.token_bytes(32)
        self._attempts: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def check_and_record(self, keys: Iterable[str]) -> int | None:
        now = self._clock()
        cutoff = now - self.window_seconds
        hashed_keys = {self._digest(key) for key in keys}
        with self._lock:
            for key in list(self._attempts):
                bucket = self._attempts[key]
                while bucket and bucket[0] <= cutoff:
                    bucket.popleft()
                if not bucket:
                    del self._attempts[key]

            blocked_for = [
                math.ceil(self.window_seconds - (now - self._attempts[key][0]))
                for key in hashed_keys
                if key in self._attempts and len(self._attempts[key]) >= self.max_attempts
            ]
            if blocked_for:
                return max(1, max(blocked_for))

            for key in hashed_keys:
                bucket = self._attempts.get(key)
                if bucket is None:
                    while len(self._attempts) >= self.max_keys:
                        self._attempts.popitem(last=False)
                    bucket = deque()
                    self._attempts[key] = bucket
                bucket.append(now)
                self._attempts.move_to_end(key)
        return None

    def clear(self, keys: Iterable[str]) -> None:
        hashed_keys = {self._digest(key) for key in keys}
        with self._lock:
            for key in hashed_keys:
                self._attempts.pop(key, None)

    def _digest(self, value: str) -> str:
        return hmac.new(self._secret, value.encode("utf-8"), hashlib.sha256).hexdigest()
