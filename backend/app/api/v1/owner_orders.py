from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import DbSession, get_owner_session, require_csrf
from app.models.accounts import Admin, AdminSession
from app.models.enums import OrderStatus, PaymentStatus
from app.schemas.owner_orders import (
    OwnerDashboardSummary,
    OwnerOrderDetailResponse,
    OwnerOrderListResponse,
    OwnerOrderStatusUpdate,
)
from app.services.owner_orders import dashboard_summary, get_order, list_orders, update_order_status

router = APIRouter(prefix="/owner", tags=["owner-orders"])
CurrentOwner = Annotated[tuple[Admin, AdminSession], Depends(get_owner_session)]


@router.get("/dashboard/summary", response_model=OwnerDashboardSummary)
async def summary(_: CurrentOwner, db: DbSession) -> OwnerDashboardSummary:
    return await dashboard_summary(db)


@router.get("/orders", response_model=OwnerOrderListResponse)
async def orders(
    _: CurrentOwner,
    db: DbSession,
    order_status: Annotated[OrderStatus | None, Query(alias="status")] = None,
    payment_status: PaymentStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> OwnerOrderListResponse:
    return await list_orders(db, order_status, payment_status, limit, offset)


@router.get("/orders/{order_id}", response_model=OwnerOrderDetailResponse)
async def order_detail(
    order_id: int, _: CurrentOwner, db: DbSession
) -> OwnerOrderDetailResponse:
    return OwnerOrderDetailResponse.model_validate(await get_order(db, order_id))


@router.patch(
    "/orders/{order_id}/status",
    response_model=OwnerOrderDetailResponse,
    dependencies=[Depends(require_csrf)],
)
async def change_order_status(
    order_id: int,
    payload: OwnerOrderStatusUpdate,
    owner: CurrentOwner,
    db: DbSession,
) -> OwnerOrderDetailResponse:
    order = await update_order_status(
        db,
        owner[0],
        order_id,
        payload.status,
        payload.customer_visible_note,
        payload.internal_note,
    )
    return OwnerOrderDetailResponse.model_validate(order)
