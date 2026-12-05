"""Bounded process-local throttling for authorized administrative requests.

This is a defense-in-depth limit, not a distributed quota. Each server
instance has its own counter; use a shared edge limit before public release.
"""
from collections import deque
from threading import Lock
from time import monotonic
from fastapi import HTTPException

class AdminRequestLimiter:
    def __init__(self, limit=120, window_seconds=60, clock=monotonic):
        self.limit = limit
        self.window = window_seconds
        self.clock = clock
        self.attempts = deque()
        self.lock = Lock()

    def check(self):
        with self.lock:
            now = self.clock()
            while self.attempts and self.attempts[0] <= now-self.window:
                self.attempts.popleft()
            if len(self.attempts) >= self.limit:
                retry = max(1, int(self.attempts[0]+self.window-now+0.999))
                raise HTTPException(429, "Too many administrative requests",
                                    headers={"Retry-After": str(retry), "Cache-Control": "private, no-store"})
            self.attempts.append(now)
