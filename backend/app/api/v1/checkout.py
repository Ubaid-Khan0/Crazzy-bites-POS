from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, status
from redis.asyncio import Redis
from sqlalchemy import select

from app.api.dependencies import AppSettings, DbSession, require_csrf
from app.models.enums import PaymentMethod
from app.models.settings import DeliveryZone
from app.schemas.checkout import (
    CheckoutOptionsResponse,
    CheckoutRequest,
    OrderReceiptResponse,
    OrderTrackingRequest,
    OrderTrackingResponse,
)
from app.services.checkout import checkout, track_order
from app.services.rate_limit import enforce_rate_limit

router = APIRouter(tags=["checkout"])


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.get("/checkout/options", response_model=CheckoutOptionsResponse)
async def checkout_options(db: DbSession) -> CheckoutOptionsResponse:
    zones = list(
        await db.scalars(
            select(DeliveryZone)
            .where(DeliveryZone.is_active.is_(True))
            .order_by(DeliveryZone.minimum_distance_km, DeliveryZone.id)
        )
    )
    return CheckoutOptionsResponse(delivery_zones=zones, payment_methods=[PaymentMethod.COD])


@router.post(
    "/orders",
    response_model=OrderReceiptResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
)
async def create_order(
    payload: CheckoutRequest,
    request: Request,
    db: DbSession,
    settings: AppSettings,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> OrderReceiptResponse:
    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        await enforce_rate_limit(
            redis,
            f"rl:order-create:{client_ip(request)}",
            settings.ORDER_CREATE_LIMIT,
            settings.ORDER_CREATE_WINDOW_SECONDS,
        )
    finally:
        await redis.aclose()
    return await checkout(
        db,
        settings,
        request.cookies.get(settings.GUEST_CART_COOKIE),
        idempotency_key,
        payload,
    )


@router.post("/orders/track", response_model=OrderTrackingResponse)
async def guest_track_order(
    payload: OrderTrackingRequest,
    request: Request,
    db: DbSession,
    settings: AppSettings,
) -> OrderTrackingResponse:
    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        await enforce_rate_limit(
            redis,
            f"rl:guest-tracking:{client_ip(request)}",
            settings.GUEST_TRACKING_LIMIT,
            settings.GUEST_TRACKING_WINDOW_SECONDS,
        )
    finally:
        await redis.aclose()
    return await track_order(db, payload.public_reference, payload.phone)
