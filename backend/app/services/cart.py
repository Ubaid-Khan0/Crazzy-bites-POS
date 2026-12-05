from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.security import keyed_hash, random_token
from app.models.cart import Cart, CartItem, CartItemOption
from app.models.menu import ModifierGroup, ModifierOption, Product, ProductVariant
from app.schemas.cart import CartItemOptionResponse, CartItemResponse, CartResponse


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


async def create_guest_cart(db: AsyncSession, settings: Settings) -> tuple[Cart, str]:
    token = random_token()
    cart = Cart(
        guest_token_hash=keyed_hash(token, settings.APP_SECRET_KEY),
        expires_at=datetime.now(UTC) + timedelta(seconds=settings.GUEST_CART_TTL_SECONDS),
    )
    db.add(cart)
    await db.commit()
    await db.refresh(cart)
    return cart, token


async def get_guest_cart(db: AsyncSession, settings: Settings, token: str | None) -> Cart:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Cart session required"
        )
    cart = await db.scalar(
        select(Cart).where(Cart.guest_token_hash == keyed_hash(token, settings.APP_SECRET_KEY))
    )
    if cart is None or _aware(cart.expires_at) <= datetime.now(UTC):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Cart session expired")
    return cart


async def _load_product(db: AsyncSession, product_id: int) -> Product:
    product = await db.scalar(
        select(Product)
        .where(Product.id == product_id, Product.is_available.is_(True))
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
            selectinload(Product.modifier_groups).selectinload(ModifierGroup.options),
        )
    )
    if product is None or not product.category.is_active:
        raise HTTPException(status_code=409, detail="Product is unavailable")
    return product


def validate_selection(
    product: Product, variant_id: int | None, option_ids: list[int]
) -> tuple[ProductVariant | None, list[ModifierOption]]:
    variants = {variant.id: variant for variant in product.variants if variant.is_available}
    variant = None
    if variant_id is not None:
        variant = variants.get(variant_id)
        if variant is None:
            raise HTTPException(status_code=422, detail="Invalid product variant")
    if len(option_ids) != len(set(option_ids)):
        raise HTTPException(status_code=422, detail="Duplicate modifier option")

    selected_ids = set(option_ids)
    selected: list[ModifierOption] = []
    known_ids: set[int] = set()
    for group in product.modifier_groups:
        available = {option.id: option for option in group.options if option.is_available}
        known_ids.update(available)
        group_ids = selected_ids.intersection(available)
        if not group.minimum_selections <= len(group_ids) <= group.maximum_selections:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Select {group.minimum_selections} to "
                    f"{group.maximum_selections} from {group.name}"
                ),
            )
        selected.extend(available[option_id] for option_id in sorted(group_ids))
    if selected_ids - known_ids:
        raise HTTPException(status_code=422, detail="Invalid modifier option")
    return variant, selected


async def add_item(
    db: AsyncSession,
    cart: Cart,
    product_id: int,
    variant_id: int | None,
    option_ids: list[int],
    quantity: int,
) -> None:
    product = await _load_product(db, product_id)
    variant, options = validate_selection(product, variant_id, option_ids)
    item = CartItem(
        cart_id=cart.id,
        product_id=product.id,
        product_variant_id=variant.id if variant else None,
        quantity=quantity,
    )
    db.add(item)
    await db.flush()
    db.add_all(
        [CartItemOption(cart_item_id=item.id, modifier_option_id=option.id) for option in options]
    )
    await db.commit()


async def update_item_quantity(
    db: AsyncSession, cart: Cart, item_id: int, quantity: int
) -> None:
    item = await db.scalar(
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.cart_id == cart.id)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Cart item not found")
    item.quantity = quantity
    await db.commit()


async def remove_item(db: AsyncSession, cart: Cart, item_id: int) -> None:
    item = await db.scalar(
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.cart_id == cart.id)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Cart item not found")
    await db.delete(item)
    await db.commit()


async def cart_response(db: AsyncSession, cart: Cart) -> CartResponse:
    loaded = await db.scalar(
        select(Cart)
        .where(Cart.id == cart.id)
        .options(
            selectinload(Cart.items).selectinload(CartItem.product),
            selectinload(Cart.items).selectinload(CartItem.variant),
            selectinload(Cart.items)
            .selectinload(CartItem.options)
            .selectinload(CartItemOption.modifier_option)
            .selectinload(ModifierOption.group),
        )
    )
    assert loaded is not None
    response_items: list[CartItemResponse] = []
    subtotal = Decimal("0.00")
    for item in sorted(loaded.items, key=lambda value: value.id):
        option_total = sum(
            (entry.modifier_option.price_adjustment for entry in item.options), Decimal("0.00")
        )
        unit_price = item.product.base_price + option_total
        if item.variant:
            unit_price += item.variant.price_adjustment
        line_total = unit_price * item.quantity
        subtotal += line_total
        response_items.append(
            CartItemResponse(
                id=item.id,
                product_id=item.product.id,
                product_name=item.product.name,
                variant_id=item.variant.id if item.variant else None,
                variant_name=item.variant.name if item.variant else None,
                quantity=item.quantity,
                unit_price=unit_price,
                line_total=line_total,
                options=[
                    CartItemOptionResponse(
                        id=entry.modifier_option.id,
                        group_name=entry.modifier_option.group.name,
                        name=entry.modifier_option.name,
                        price_adjustment=entry.modifier_option.price_adjustment,
                    )
                    for entry in item.options
                ],
            )
        )
    return CartResponse(id=loaded.id, items=response_items, subtotal=subtotal)
