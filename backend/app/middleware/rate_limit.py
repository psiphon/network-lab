import os
import time
from typing import Callable
from starlette.requests import Request
from starlette.responses import PlainTextResponse

try:
    import redis.asyncio as aioredis
except Exception:
    aioredis = None


class RateLimitMiddleware:
    """Rate limiter middleware.

    - If `REDIS_URL` is provided, perform atomic INCR with expiry using Redis (recommended for production).
    - Otherwise fallback to simple in-memory sliding window (best-effort, per-process).
    """

    def __init__(self, app: Callable):
        self.app = app
        self.limit = int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))
        self.redis_url = os.getenv('REDIS_URL')
        self.in_memory = {}
        self.redis = None
        if self.redis_url and aioredis:
            try:
                self.redis = aioredis.from_url(self.redis_url, decode_responses=True)
            except Exception:
                self.redis = None

    async def _check_redis(self, key: str) -> bool:
        # Use a per-minute key: rl:{key}:{minute_ts}
        minute = int(time.time() // 60)
        rkey = f"rl:{key}:{minute}"
        try:
            val = await self.redis.incr(rkey)
            if val == 1:
                # set expiry slightly longer than a minute
                await self.redis.expire(rkey, 70)
            return val <= self.limit
        except Exception:
            return True

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        key = request.headers.get('x-api-key') or (request.client.host if request.client else 'unknown')

        # Prefer Redis when available
        if self.redis:
            ok = await self._check_redis(key)
            if not ok:
                resp = PlainTextResponse('rate limit exceeded', status_code=429)
                await resp(scope, receive, send)
                return
        else:
            # in-memory fallback: simple minute-bucket counter
            minute = int(time.time() // 60)
            bucket = self.in_memory.get(key, {})
            if bucket.get('minute') != minute:
                bucket = {'minute': minute, 'count': 0}
            bucket['count'] += 1
            self.in_memory[key] = bucket
            if bucket['count'] > self.limit:
                resp = PlainTextResponse('rate limit exceeded', status_code=429)
                await resp(scope, receive, send)
                return

        await self.app(scope, receive, send)
