from fastapi import HTTPException, status
from redis.asyncio import Redis
from redis.exceptions import RedisError


async def enforce_rate_limit(redis: Redis, key: str, limit: int, window: int) -> None:
    try:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window)
    except RedisError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is temporarily unavailable",
        ) from exc
    if count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts; try again later",
            headers={"Retry-After": str(window)},
        )
