from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.accounts import Admin, AuditLog
from app.models.enums import FulfillmentType, OrderStatus, PaymentStatus
from app.models.orders import Order, OrderItem, OrderStatusHistory
from app.schemas.owner_orders import OwnerDashboardSummary, OwnerOrderListResponse

TRANSITIONS: dict[str, set[str]] = {
    OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.REJECTED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
    OrderStatus.PREPARING: {
        OrderStatus.READY_FOR_PICKUP,
        OrderStatus.OUT_FOR_DELIVERY,
        OrderStatus.CANCELLED,
    },
    OrderStatus.READY_FOR_PICKUP: {OrderStatus.COMPLETED},
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.COMPLETED},
}


async def list_orders(
    db: AsyncSession,
    order_status: str | None,
    payment_status: str | None,
    limit: int,
    offset: int,
) -> OwnerOrderListResponse:
    filters = []
    if order_status:
        filters.append(Order.order_status == order_status)
    if payment_status:
        filters.append(Order.payment_status == payment_status)
    total = await db.scalar(select(func.count()).select_from(Order).where(*filters)) or 0
    orders = list(
        await db.scalars(
            select(Order)
            .where(*filters)
            .order_by(Order.created_at.desc(), Order.id.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return OwnerOrderListResponse(items=orders, total=total)


async def get_order(db: AsyncSession, order_id: int, lock: bool = False) -> Order:
    query = (
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items).selectinload(OrderItem.options))
    )
    if lock:
        query = query.with_for_update()
    order = await db.scalar(query)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


async def update_order_status(
    db: AsyncSession,
    admin: Admin,
    order_id: int,
    new_status: str,
    customer_visible_note: str | None,
    internal_note: str | None,
) -> Order:
    # Authentication performs a read on this request-scoped session. End that read
    # transaction before opening the status mutation transaction and taking a row lock.
    await db.commit()
    async with db.begin():
        order = await get_order(db, order_id, lock=True)
        allowed = TRANSITIONS.get(order.order_status, set())
        if new_status not in allowed:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot change order from {order.order_status} to {new_status}",
            )
        if (
            new_status == OrderStatus.READY_FOR_PICKUP
            and order.fulfillment_type != FulfillmentType.PICKUP
        ):
            raise HTTPException(
                status_code=409, detail="Delivery orders cannot be ready for pickup"
            )
        if (
            new_status == OrderStatus.OUT_FOR_DELIVERY
            and order.fulfillment_type != FulfillmentType.DELIVERY
        ):
            raise HTTPException(status_code=409, detail="Pickup orders cannot be out for delivery")
        now = datetime.now(UTC)
        previous_status = order.order_status
        order.order_status = new_status
        if new_status == OrderStatus.CONFIRMED:
            order.confirmed_at = now
        elif new_status == OrderStatus.COMPLETED:
            order.completed_at = now
        elif new_status == OrderStatus.CANCELLED:
            order.cancelled_at = now
        db.add(
            OrderStatusHistory(
                order_id=order.id,
                previous_status=previous_status,
                new_status=new_status,
                actor_type="admin",
                actor_id=admin.id,
                customer_visible_note=customer_visible_note,
                internal_note=internal_note,
                created_at=now,
            )
        )
        db.add(
            AuditLog(
                actor_type="admin",
                actor_id=admin.id,
                event_type="order.status_changed",
                target_type="order",
                target_id=order.id,
                metadata_json=f'{{"from":"{previous_status}","to":"{new_status}"}}',
                created_at=now,
            )
        )
    return await get_order(db, order_id)


async def dashboard_summary(db: AsyncSession) -> OwnerDashboardSummary:
    today = datetime.now(UTC).date()
    pending = await db.scalar(
        select(func.count()).select_from(Order).where(Order.order_status == OrderStatus.PENDING)
    )
    active_statuses = [
        OrderStatus.CONFIRMED,
        OrderStatus.PREPARING,
        OrderStatus.READY_FOR_PICKUP,
        OrderStatus.OUT_FOR_DELIVERY,
    ]
    active = await db.scalar(
        select(func.count()).select_from(Order).where(Order.order_status.in_(active_statuses))
    )
    unpaid = await db.scalar(
        select(func.count()).select_from(Order).where(Order.payment_status == PaymentStatus.UNPAID)
    )
    completed = await db.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.order_status == OrderStatus.COMPLETED, func.date(Order.completed_at) == today)
    )
    return OwnerDashboardSummary(
        pending_orders=pending or 0,
        active_orders=active or 0,
        unpaid_orders=unpaid or 0,
        completed_today=completed or 0,
    )
