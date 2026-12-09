"""Fixed-window rate limiting. Redis use karta hai; Redis na mile toh memory."""
import logging
import threading
import time

import redis
from fastapi import Depends, HTTPException, Request

from app.core.config import settings
from app.core.security import get_current_user
from app.models import User

logger = logging.getLogger("bi_agent")


class RateLimiter:
    def __init__(self, url: str):
        self.redis = None
        if url:
            try:
                self.redis = redis.Redis.from_url(url, socket_timeout=1, socket_connect_timeout=1)
            except ValueError:
                logger.warning("Invalid REDIS_URL, using in-memory rate limiting")
        self.memory = {}
        self.lock = threading.Lock()

    def hit(self, key: str, window: int) -> int:
        """Is window mein ab tak kitni requests hui."""
        bucket = f"rl:{key}:{int(time.time() // window)}"
        if self.redis is not None:
            try:
                pipe = self.redis.pipeline()
                pipe.incr(bucket)
                pipe.expire(bucket, window)
                return pipe.execute()[0]
            except redis.RedisError as e:
                logger.warning("Redis unavailable, using in-memory rate limiting: %s", e)
        now = time.time()
        with self.lock:
            self.memory = {k: v for k, v in self.memory.items() if v[1] > now}
            count = self.memory.get(bucket, (0, 0))[0] + 1
            self.memory[bucket] = (count, now + window)
            return count

    def check(self, key: str, limit: int, window: int, message: str):
        if self.hit(key, window) > limit:
            raise HTTPException(status_code=429, detail=message, headers={"Retry-After": str(window)})


limiter = RateLimiter(settings.REDIS_URL)


def limit_query(user: User = Depends(get_current_user)) -> User:
    limiter.check(f"query:user:{user.id}", settings.QUERY_LIMIT_PER_MINUTE, 60,
                  "Too many questions. Please wait a minute.")
    # Naye accounts bana kar bhi LLM quota khatam na ho
    limiter.check("query:global", settings.QUERY_LIMIT_PER_DAY_GLOBAL, 86400,
                  "The daily demo limit has been reached. Please try again tomorrow.")
    return user


def limit_auth(request: Request):
    # Proxy (Render) ke peeche asli IP X-Forwarded-For mein hota hai. Ye header
    # spoof ho sakta hai, isliye LLM quota ki suraksha global limit se hai.
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    ip = forwarded or (request.client.host if request.client else "unknown")
    limiter.check(f"auth:{ip}", settings.AUTH_LIMIT_PER_MINUTE, 60,
                  "Too many attempts. Please wait a minute.")
