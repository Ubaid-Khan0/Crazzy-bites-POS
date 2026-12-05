import re
import secrets
from datetime import UTC, datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.security import keyed_hash
from app.models.cart import Cart, CartItem, CartItemOption
from app.models.enums import FulfillmentType, OrderStatus, PaymentMethod, PaymentStatus
from app.models.menu import ModifierGroup, ModifierOption, Product
from app.models.orders import Order, OrderItem, OrderItemOption, OrderStatusHistory, Payment
from app.models.settings import DeliveryZone
from app.schemas.checkout import CheckoutRequest, OrderReceiptResponse, OrderTrackingResponse
from app.services.cart import validate_selection


def normalize_phone(value: str) -> str:
    prefix = "+" if value.strip().startswith("+") else ""
    digits = re.sub(r"\D", "", value)
    if not 7 <= len(digits) <= 15:
        raise HTTPException(status_code=422, detail="Invalid phone number")
    return prefix + digits


def receipt(order: Order) -> OrderReceiptResponse:
    return OrderReceiptResponse(
        public_reference=order.public_reference,
        order_status=order.order_status,
        payment_status=order.payment_status,
        fulfillment_type=order.fulfillment_type,
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        total=order.total,
    )


async def checkout(
    db: AsyncSession,
    settings: Settings,
    cart_token: str | None,
    idempotency_key: str,
    payload: CheckoutRequest,
) -> OrderReceiptResponse:
    if not cart_token:
        raise HTTPException(status_code=401, detail="Cart session required")
    if not 16 <= len(idempotency_key) <= 64:
        raise HTTPException(status_code=422, detail="Invalid idempotency key")
    normalized_phone = normalize_phone(payload.customer_phone)

    async with db.begin():
        cart = await db.scalar(
            select(Cart)
            .where(Cart.guest_token_hash == keyed_hash(cart_token, settings.APP_SECRET_KEY))
            .with_for_update()
        )
        if cart is None or cart.expires_at.replace(tzinfo=UTC) <= datetime.now(UTC):
            raise HTTPException(status_code=401, detail="Cart session expired")
        existing = await db.scalar(select(Order).where(Order.idempotency_key == idempotency_key))
        if existing:
            if existing.normalized_phone != normalized_phone:
                raise HTTPException(status_code=409, detail="Idempotency key already used")
            return receipt(existing)
        items = list(
            await db.scalars(
                select(CartItem)
                .where(CartItem.cart_id == cart.id)
                .options(
                    selectinload(CartItem.product).selectinload(Product.category),
                    selectinload(CartItem.product).selectinload(Product.variants),
                    selectinload(CartItem.product)
                    .selectinload(Product.modifier_groups)
                    .selectinload(ModifierGroup.options),
                    selectinload(CartItem.options)
                    .selectinload(CartItemOption.modifier_option)
                    .selectinload(ModifierOption.group),
                )
                .with_for_update()
            )
        )
        if not items:
            raise HTTPException(status_code=409, detail="Cart is empty")

        delivery_fee = Decimal("0.00")
        if payload.fulfillment_type == FulfillmentType.DELIVERY:
            zone = await db.scalar(
                select(DeliveryZone).where(
                    DeliveryZone.id == payload.delivery_zone_id,
                    DeliveryZone.is_active.is_(True),
                )
            )
            if zone is None:
                raise HTTPException(status_code=409, detail="Delivery zone is unavailable")
            delivery_fee = zone.fee

        order = Order(
            public_reference="CB-" + secrets.token_hex(5).upper(),
            idempotency_key=idempotency_key,
            customer_name=payload.customer_name,
            customer_phone=payload.customer_phone.strip(),
            normalized_phone=normalized_phone,
            customer_email=payload.customer_email,
            fulfillment_type=payload.fulfillment_type,
            order_status=OrderStatus.PENDING,
            payment_status=PaymentStatus.UNPAID,
            address_line_1=payload.address_line_1,
            address_line_2=payload.address_line_2,
            area=payload.area,
            city=payload.city,
            customer_notes=payload.customer_notes,
            subtotal=Decimal("0.00"),
            delivery_fee=delivery_fee,
            total=Decimal("0.00"),
        )
        db.add(order)
        await db.flush()

        subtotal = Decimal("0.00")
        for item in items:
            product = item.product
            if not product.is_available or not product.category.is_active:
                raise HTTPException(status_code=409, detail=f"{product.name} is unavailable")
            option_ids = [entry.modifier_option_id for entry in item.options]
            variant, selected_options = validate_selection(
                product, item.product_variant_id, option_ids
            )
            unit_price = product.base_price
            if variant:
                unit_price += variant.price_adjustment
            unit_price += sum(
                (option.price_adjustment for option in selected_options), Decimal("0.00")
            )
            line_total = unit_price * item.quantity
            subtotal += line_total
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                variant_name=variant.name if variant else None,
                quantity=item.quantity,
                unit_price=unit_price,
                line_total=line_total,
            )
            db.add(order_item)
            await db.flush()
            option_by_id: dict[int, ModifierOption] = {
                option.id: option for option in selected_options
            }
            for cart_option in item.options:
                option = option_by_id[cart_option.modifier_option_id]
                db.add(
                    OrderItemOption(
                        order_item_id=order_item.id,
                        group_name=option.group.name,
                        option_name=option.name,
                        price_adjustment=option.price_adjustment,
                    )
                )

        order.subtotal = subtotal
        order.total = subtotal + delivery_fee
        db.add(
            Payment(
                order_id=order.id,
                method=PaymentMethod.COD,
                status=PaymentStatus.UNPAID,
                amount=order.total,
            )
        )
        db.add(
            OrderStatusHistory(
                order_id=order.id,
                previous_status=None,
                new_status=OrderStatus.PENDING,
                actor_type="customer",
                created_at=datetime.now(UTC),
            )
        )
        await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
        await db.flush()
        result = receipt(order)
    return result


async def track_order(
    db: AsyncSession, public_reference: str, phone: str
) -> OrderTrackingResponse:
    order = await db.scalar(
        select(Order).where(
            Order.public_reference == public_reference.strip().upper(),
            Order.normalized_phone == normalize_phone(phone),
        )
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    base = receipt(order).model_dump()
    return OrderTrackingResponse(**base, created_at=order.created_at.isoformat())
