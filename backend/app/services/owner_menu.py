import re
import unicodedata
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.models.accounts import Admin, AuditLog
from app.models.menu import (
    Category,
    ModifierGroup,
    ModifierOption,
    Product,
    ProductImage,
    ProductVariant,
)
from app.schemas.owner_menu import (
    CategoryInput,
    CategoryPatch,
    ModifierGroupInput,
    OwnerMenuResponse,
    ProductInput,
    ProductPatch,
    VariantInput,
)


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.casefold()).strip("-")
    if not slug:
        raise HTTPException(status_code=422, detail="Name cannot produce a valid slug")
    return slug


def audit(admin: Admin, event: str, target: str, target_id: int) -> AuditLog:
    return AuditLog(
        actor_type="admin",
        actor_id=admin.id,
        event_type=event,
        target_type=target,
        target_id=target_id,
        created_at=datetime.now(UTC),
    )


async def owner_menu(db: AsyncSession) -> OwnerMenuResponse:
    categories = list(
        await db.scalars(select(Category).order_by(Category.display_order, Category.id))
    )
    products = list(
        await db.scalars(
            select(Product)
            .options(
                selectinload(Product.variants),
                selectinload(Product.modifier_groups).selectinload(ModifierGroup.options),
                selectinload(Product.images),
            )
            .order_by(Product.display_order, Product.id)
        )
    )
    groups = list(
        await db.scalars(
            select(ModifierGroup)
            .options(selectinload(ModifierGroup.options))
            .order_by(ModifierGroup.id)
        )
    )
    return OwnerMenuResponse(categories=categories, products=products, modifier_groups=groups)


async def create_category(
    db: AsyncSession, admin: Admin, payload: CategoryInput
) -> Category:
    await db.commit()
    category = Category(
        name=payload.name.strip(),
        slug=payload.slug or slugify(payload.name),
        display_order=payload.display_order,
        is_active=payload.is_active,
    )
    try:
        async with db.begin():
            db.add(category)
            await db.flush()
            db.add(audit(admin, "menu.category_created", "category", category.id))
    except IntegrityError:
        raise HTTPException(
            status_code=409, detail="Category name or slug already exists"
        ) from None
    return category


async def update_category(
    db: AsyncSession, admin: Admin, category_id: int, payload: CategoryPatch
) -> Category:
    await db.commit()
    async with db.begin():
        category = await db.get(Category, category_id, with_for_update=True)
        if category is None:
            raise HTTPException(status_code=404, detail="Category not found")
        changes = payload.model_dump(exclude_unset=True)
        if "name" in changes:
            changes["name"] = changes["name"].strip()
        for key, value in changes.items():
            setattr(category, key, value)
        db.add(audit(admin, "menu.category_updated", "category", category.id))
        try:
            await db.flush()
        except IntegrityError:
            raise HTTPException(
                status_code=409, detail="Category name or slug already exists"
            ) from None
    return category


def add_variants(product: Product, variants: list[VariantInput]) -> None:
    product.variants = [
        ProductVariant(
            name=item.name.strip(),
            price_adjustment=item.price_adjustment,
            display_order=item.display_order,
            is_available=item.is_available,
        )
        for item in variants
    ]


async def resolve_groups(db: AsyncSession, ids: list[int]) -> list[ModifierGroup]:
    if len(ids) != len(set(ids)):
        raise HTTPException(status_code=422, detail="Duplicate modifier group")
    groups = list(await db.scalars(select(ModifierGroup).where(ModifierGroup.id.in_(ids))))
    if len(groups) != len(ids):
        raise HTTPException(status_code=422, detail="Unknown modifier group")
    by_id = {group.id: group for group in groups}
    return [by_id[group_id] for group_id in ids]


async def create_product(
    db: AsyncSession, admin: Admin, payload: ProductInput
) -> Product:
    await db.commit()
    async with db.begin():
        if await db.get(Category, payload.category_id) is None:
            raise HTTPException(status_code=422, detail="Unknown category")
        product = Product(
            category_id=payload.category_id,
            name=payload.name.strip(),
            slug=payload.slug or slugify(payload.name),
            description=payload.description.strip() if payload.description else None,
            base_price=payload.base_price,
            display_order=payload.display_order,
            is_featured=payload.is_featured,
            is_available=payload.is_available,
        )
        add_variants(product, payload.variants)
        product.modifier_groups = await resolve_groups(db, payload.modifier_group_ids)
        db.add(product)
        try:
            await db.flush()
        except IntegrityError:
            raise HTTPException(status_code=409, detail="Product slug already exists") from None
        db.add(audit(admin, "menu.product_created", "product", product.id))
    return await get_product(db, product.id)


async def get_product(db: AsyncSession, product_id: int) -> Product:
    product = await db.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(
            selectinload(Product.variants),
            selectinload(Product.modifier_groups).selectinload(ModifierGroup.options),
            selectinload(Product.images),
        )
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


async def update_product(
    db: AsyncSession, admin: Admin, product_id: int, payload: ProductPatch
) -> Product:
    await db.commit()
    async with db.begin():
        product = await db.scalar(
            select(Product)
            .where(Product.id == product_id)
            .options(
                selectinload(Product.variants),
                selectinload(Product.modifier_groups),
            )
            .with_for_update()
        )
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        values = payload.model_dump(exclude_unset=True, exclude={"variants", "modifier_group_ids"})
        if "category_id" in values and await db.get(Category, values["category_id"]) is None:
            raise HTTPException(status_code=422, detail="Unknown category")
        if "name" in values:
            values["name"] = values["name"].strip()
        if "description" in values and values["description"]:
            values["description"] = values["description"].strip()
        for key, value in values.items():
            setattr(product, key, value)
        if payload.variants is not None:
            await db.execute(delete(ProductVariant).where(ProductVariant.product_id == product.id))
            add_variants(product, payload.variants)
        if payload.modifier_group_ids is not None:
            product.modifier_groups = await resolve_groups(db, payload.modifier_group_ids)
        db.add(audit(admin, "menu.product_updated", "product", product.id))
        try:
            await db.flush()
        except IntegrityError:
            raise HTTPException(status_code=409, detail="Product slug already exists") from None
    return await get_product(db, product.id)


async def save_modifier_group(
    db: AsyncSession,
    admin: Admin,
    payload: ModifierGroupInput,
    group_id: int | None = None,
) -> ModifierGroup:
    await db.commit()
    async with db.begin():
        group = (
            await db.scalar(
                select(ModifierGroup)
                .where(ModifierGroup.id == group_id)
                .options(selectinload(ModifierGroup.options))
                .with_for_update()
            )
            if group_id
            else None
        )
        if group_id and group is None:
            raise HTTPException(status_code=404, detail="Modifier group not found")
        if group is None:
            group = ModifierGroup()
            db.add(group)
        group.name = payload.name.strip()
        group.minimum_selections = payload.minimum_selections
        group.maximum_selections = payload.maximum_selections
        if group.id:
            await db.execute(
                delete(ModifierOption).where(ModifierOption.modifier_group_id == group.id)
            )
        group.options = [
            ModifierOption(
                name=item.name.strip(),
                price_adjustment=item.price_adjustment,
                display_order=item.display_order,
                is_available=item.is_available,
            )
            for item in payload.options
        ]
        try:
            await db.flush()
        except IntegrityError:
            raise HTTPException(
                status_code=409, detail="Modifier group name already exists"
            ) from None
        db.add(
            audit(
                admin,
                "menu.modifier_group_updated" if group_id else "menu.modifier_group_created",
                "modifier_group",
                group.id,
            )
        )
    return await db.scalar(
        select(ModifierGroup)
        .where(ModifierGroup.id == group.id)
        .options(selectinload(ModifierGroup.options))
    )


async def process_product_image(
    settings: Settings, upload: UploadFile
) -> tuple[bytes, str, str]:
    raw = await upload.read(settings.MAX_PRODUCT_IMAGE_BYTES + 1)
    if len(raw) > settings.MAX_PRODUCT_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image is too large")
    try:
        with Image.open(BytesIO(raw)) as image:
            if image.width * image.height > settings.MAX_PRODUCT_IMAGE_PIXELS:
                raise HTTPException(status_code=422, detail="Image dimensions are too large")
            image.load()
            image = image.convert("RGB")
            output = BytesIO()
            image.save(output, format="WEBP", quality=88, method=6)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(status_code=422, detail="Invalid image file") from None
    filename = f"{uuid4().hex}.webp"
    return output.getvalue(), filename, "image/webp"


async def add_product_image(
    db: AsyncSession,
    settings: Settings,
    admin: Admin,
    product_id: int,
    upload: UploadFile,
    alt_text: str,
) -> ProductImage:
    if not alt_text.strip() or len(alt_text) > 255:
        raise HTTPException(status_code=422, detail="Alt text is required")
    data, filename, mime_type = await process_product_image(settings, upload)
    image_dir = (settings.PRIVATE_UPLOAD_ROOT / "product-images").resolve()
    image_dir.mkdir(parents=True, exist_ok=True)
    path = (image_dir / filename).resolve()
    if image_dir not in path.parents:
        raise HTTPException(status_code=500, detail="Invalid storage path")
    await db.commit()
    path.write_bytes(data)
    image = ProductImage(
        product_id=product_id,
        storage_key=f"product-images/{filename}",
        alt_text=alt_text.strip(),
        display_order=0,
    )
    try:
        async with db.begin():
            if await db.get(Product, product_id) is None:
                raise HTTPException(status_code=404, detail="Product not found")
            db.add(image)
            await db.flush()
            db.add(audit(admin, "menu.product_image_added", "product", product_id))
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return image


def product_image_path(settings: Settings, image: ProductImage) -> Path:
    root = settings.PRIVATE_UPLOAD_ROOT.resolve()
    path = (root / image.storage_key).resolve()
    if root not in path.parents:
        raise HTTPException(status_code=404, detail="Image not found")
    return path
