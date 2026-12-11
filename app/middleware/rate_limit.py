import asyncio
import time
from starlette.responses import JSONResponse
from app.core.config import settings


class RateLimitMiddleware:
    def __init__(self, app):
        self.app = app
        self.limit = settings.RATE_LIMIT_REQUESTS
        self.window = settings.RATE_LIMIT_WINDOW_SECONDS

        self.requests = {}
        self.lock = asyncio.Lock()
        self.request_count = 0

        # These endpoints don't use the normal client rate limit.
        self.exempt_paths = {"/health", "/telegram/webhook",}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"]
        method = scope["method"]

        if method == "OPTIONS" or path in self.exempt_paths:
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        client_ip = client[0] if client else "unknown"

        now = time.monotonic()

        async with self.lock:
            window_start, count = self.requests.get(client_ip, (now, 0))

            if now - window_start >= self.window:
                window_start = now
                count = 0

            count += 1
            self.requests[client_ip] = (window_start, count)

            self.request_count += 1

            # Periodically remove expired entries.
            if self.request_count % 256 == 0:
                self.requests = {
                    ip: entry
                    for ip, entry in self.requests.items()
                    if now - entry[0] < self.window
                }

            remaining = max(0, self.limit - count)
            retry_after = max(1, int(self.window - (now - window_start)) + 1,)

        if count > self.limit:
            response = JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."},
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self.limit),
                    "X-RateLimit-Remaining": "0",
                },
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
