import time
from collections import defaultdict

from fastapi import HTTPException, Request, status


class RateLimiter:
    """In-memory fixed-window rate limiter.

    In-memory means each server process keeps its own counters: fine for
    this app's current single free-tier instance, but counters reset on
    restart/redeploy, and a horizontally scaled deployment would need a
    shared store (e.g. Redis) instead — otherwise each instance counts
    independently and the real limit is effectively (this number x
    instance count).
    """

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str) -> None:
        now = time.monotonic()
        window_start = now - self.window_seconds

        hits = self._hits[key]
        while hits and hits[0] < window_start:
            hits.pop(0)

        if len(hits) >= self.max_requests:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Too many requests. Please try again later.",
            )
        hits.append(now)


login_limiter = RateLimiter(max_requests=5, window_seconds=15 * 60)
note_creation_limiter = RateLimiter(max_requests=50, window_seconds=60 * 60)


def rate_limit_login(request: Request) -> None:
    # fastapi-users generates the login AND logout routes internally, so
    # this can only be attached at the router-include level (both routes
    # share it) — the path check is what keeps the limit from also
    # counting logout calls. See app/routes/auth.py for the wiring.
    if request.url.path.endswith("/login"):
        # request.client.host is the direct TCP peer. Behind a reverse
        # proxy (e.g. Render) that's the proxy's IP, not the real
        # visitor's, so in that deployment every visitor would currently
        # share one bucket — fine for local testing and for a single
        # low-traffic instance, a known gap to close (trust
        # X-Forwarded-For from the proxy specifically) before it matters.
        client_ip = request.client.host if request.client else "unknown"
        login_limiter.check(f"ip:{client_ip}")
