from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.accounts import Admin, AuditLog
from app.models.enums import PaymentStatus
from app.models.orders import Payment
from app.models.settings import DeliveryZone, OperatingHour
from app.schemas.owner_operations import (
    DeliveryZoneInput,
    OperatingHoursUpdate,
    OwnerOperationsSettings,
    OwnerPaymentResponse,
)

PAYMENT_TRANSITIONS: dict[str, set[str]] = {
    PaymentStatus.UNPAID: {PaymentStatus.VERIFIED},
    PaymentStatus.PENDING_VERIFICATION: {PaymentStatus.VERIFIED, PaymentStatus.REJECTED},
    PaymentStatus.VERIFIED: {PaymentStatus.REFUNDED},
}


def payment_response(payment: Payment) -> OwnerPaymentResponse:
    return OwnerPaymentResponse(
        id=payment.id,
        order_id=payment.order_id,
        order_reference=payment.order.public_reference,
        customer_name=payment.order.customer_name,
        method=payment.method,
        status=payment.status,
        amount=payment.amount,
        rejection_reason=payment.rejection_reason,
        has_proof=payment.proof is not None,
        created_at=payment.created_at,
    )


async def list_payments(db: AsyncSession, status: str | None) -> list[OwnerPaymentResponse]:
    query = (
        select(Payment)
        .options(selectinload(Payment.order), selectinload(Payment.proof))
        .order_by(Payment.created_at.desc(), Payment.id.desc())
    )
    if status:
        query = query.where(Payment.status == status)
    return [payment_response(item) for item in await db.scalars(query)]


async def update_payment_status(
    db: AsyncSession,
    admin: Admin,
    payment_id: int,
    new_status: str,
    rejection_reason: str | None,
) -> OwnerPaymentResponse:
    await db.commit()
    async with db.begin():
        payment = await db.scalar(
            select(Payment)
            .where(Payment.id == payment_id)
            .options(selectinload(Payment.order), selectinload(Payment.proof))
            .with_for_update()
        )
        if payment is None:
            raise HTTPException(status_code=404, detail="Payment not found")
        previous = payment.status
        if new_status not in PAYMENT_TRANSITIONS.get(previous, set()):
            raise HTTPException(
                status_code=409, detail=f"Cannot change payment from {previous} to {new_status}"
            )
        now = datetime.now(UTC)
        payment.status = new_status
        payment.order.payment_status = new_status
        payment.reviewed_by_admin_id = admin.id
        payment.rejection_reason = (
            rejection_reason if new_status == PaymentStatus.REJECTED else None
        )
        if new_status == PaymentStatus.VERIFIED:
            payment.verified_at = now
        elif new_status == PaymentStatus.REFUNDED:
            payment.refunded_at = now
        db.add(
            AuditLog(
                actor_type="admin",
                actor_id=admin.id,
                event_type="payment.status_changed",
                target_type="payment",
                target_id=payment.id,
                metadata_json=f'{{"from":"{previous}","to":"{new_status}"}}',
                created_at=now,
            )
        )
    return payment_response(payment)


async def operations_settings(db: AsyncSession) -> OwnerOperationsSettings:
    zones = list(
        await db.scalars(
            select(DeliveryZone).order_by(DeliveryZone.minimum_distance_km, DeliveryZone.id)
        )
    )
    hours = list(await db.scalars(select(OperatingHour).order_by(OperatingHour.weekday)))
    return OwnerOperationsSettings(delivery_zones=zones, operating_hours=hours)


async def save_delivery_zone(
    db: AsyncSession,
    admin: Admin,
    payload: DeliveryZoneInput,
    zone_id: int | None = None,
) -> DeliveryZone:
    await db.commit()
    async with db.begin():
        zone = await db.get(DeliveryZone, zone_id, with_for_update=True) if zone_id else None
        if zone_id and zone is None:
            raise HTTPException(status_code=404, detail="Delivery zone not found")
        if zone is None:
            zone = DeliveryZone()
            db.add(zone)
        for key, value in payload.model_dump().items():
            setattr(zone, key, value.strip() if key == "name" else value)
        try:
            await db.flush()
        except IntegrityError:
            raise HTTPException(
                status_code=409, detail="Delivery zone name already exists"
            ) from None
        db.add(
            AuditLog(
                actor_type="admin",
                actor_id=admin.id,
                event_type=(
                    "settings.delivery_zone_updated"
                    if zone_id
                    else "settings.delivery_zone_created"
                ),
                target_type="delivery_zone",
                target_id=zone.id,
                created_at=datetime.now(UTC),
            )
        )
    return zone


async def save_operating_hours(
    db: AsyncSession, admin: Admin, payload: OperatingHoursUpdate
) -> list[OperatingHour]:
    await db.commit()
    async with db.begin():
        existing = {
            item.weekday: item
            for item in await db.scalars(
                select(OperatingHour).order_by(OperatingHour.weekday).with_for_update()
            )
        }
        for day in payload.days:
            record = existing.get(day.weekday) or OperatingHour(weekday=day.weekday)
            record.opens_at = None if day.is_closed else day.opens_at
            record.closes_at = None if day.is_closed else day.closes_at
            record.is_closed = day.is_closed
            db.add(record)
        db.add(
            AuditLog(
                actor_type="admin",
                actor_id=admin.id,
                event_type="settings.operating_hours_updated",
                target_type="operating_hours",
                created_at=datetime.now(UTC),
            )
        )
    return list(await db.scalars(select(OperatingHour).order_by(OperatingHour.weekday)))
