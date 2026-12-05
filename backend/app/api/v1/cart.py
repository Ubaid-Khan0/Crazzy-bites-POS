from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.api.dependencies import AppSettings, DbSession, require_csrf
from app.core.security import random_token
from app.schemas.cart import AddCartItemRequest, CartResponse, UpdateCartItemRequest
from app.schemas.owner_auth import MessageResponse
from app.services.cart import (
    add_item,
    cart_response,
    create_guest_cart,
    get_guest_cart,
    remove_item,
    update_item_quantity,
)

router = APIRouter(prefix="/cart", tags=["cart"])


def set_cart_cookies(
    response: Response, settings: AppSettings, cart_token: str, csrf_token: str
) -> None:
    secure = settings.APP_ENV != "development"
    response.set_cookie(
        settings.GUEST_CART_COOKIE,
        cart_token,
        max_age=settings.GUEST_CART_TTL_SECONDS,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        settings.CSRF_COOKIE,
        csrf_token,
        max_age=settings.GUEST_CART_TTL_SECONDS,
        httponly=False,
        secure=secure,
        samesite="strict",
        path="/",
    )


@router.post("/session", response_model=CartResponse, status_code=status.HTTP_201_CREATED)
async def start_cart(response: Response, db: DbSession, settings: AppSettings) -> CartResponse:
    cart, token = await create_guest_cart(db, settings)
    set_cart_cookies(response, settings, token, random_token())
    return await cart_response(db, cart)


@router.get("", response_model=CartResponse)
async def get_cart(request: Request, db: DbSession, settings: AppSettings) -> CartResponse:
    cart = await get_guest_cart(db, settings, request.cookies.get(settings.GUEST_CART_COOKIE))
    return await cart_response(db, cart)


@router.post(
    "/items",
    response_model=CartResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
)
async def create_cart_item(
    payload: AddCartItemRequest, request: Request, db: DbSession, settings: AppSettings
) -> CartResponse:
    if payload.quantity > settings.CART_MAX_ITEM_QUANTITY:
        raise HTTPException(status_code=422, detail="Quantity exceeds the allowed maximum")
    cart = await get_guest_cart(db, settings, request.cookies.get(settings.GUEST_CART_COOKIE))
    await add_item(
        db,
        cart,
        payload.product_id,
        payload.variant_id,
        payload.option_ids,
        payload.quantity,
    )
    return await cart_response(db, cart)


@router.patch(
    "/items/{item_id}", response_model=CartResponse, dependencies=[Depends(require_csrf)]
)
async def update_cart_item(
    item_id: int,
    payload: UpdateCartItemRequest,
    request: Request,
    db: DbSession,
    settings: AppSettings,
) -> CartResponse:
    if payload.quantity > settings.CART_MAX_ITEM_QUANTITY:
        raise HTTPException(status_code=422, detail="Quantity exceeds the allowed maximum")
    cart = await get_guest_cart(db, settings, request.cookies.get(settings.GUEST_CART_COOKIE))
    await update_item_quantity(db, cart, item_id, payload.quantity)
    return await cart_response(db, cart)


@router.delete(
    "/items/{item_id}", response_model=MessageResponse, dependencies=[Depends(require_csrf)]
)
async def delete_cart_item(
    item_id: int, request: Request, db: DbSession, settings: AppSettings
) -> MessageResponse:
    cart = await get_guest_cart(db, settings, request.cookies.get(settings.GUEST_CART_COOKIE))
    await remove_item(db, cart, item_id)
    return MessageResponse(message="Cart item removed")
