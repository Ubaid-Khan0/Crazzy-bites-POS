from fastapi import APIRouter, Response, status
from redis.asyncio import Redis
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import engine
from app.schemas.health import DependencyStatus, LiveHealthResponse, ReadyHealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", response_model=LiveHealthResponse)
async def live() -> LiveHealthResponse:
    return LiveHealthResponse()


@router.get("/ready", response_model=ReadyHealthResponse)
async def ready(response: Response) -> ReadyHealthResponse:
    database_ok = False
    redis_ok = False

    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        database_ok = True
    except Exception:
        database_ok = False

    redis_client = Redis.from_url(get_settings().REDIS_URL, socket_connect_timeout=1)
    try:
        redis_ok = bool(await redis_client.ping())
    except Exception:
        redis_ok = False
    finally:
        await redis_client.aclose()

    is_ready = database_ok and redis_ok
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadyHealthResponse(
        status="ready" if is_ready else "degraded",
        dependencies=DependencyStatus(database=database_ok, redis=redis_ok),
    )
