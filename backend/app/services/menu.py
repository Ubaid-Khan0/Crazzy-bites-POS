from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.menu import Category, ModifierGroup, Product


async def get_public_menu(db: AsyncSession) -> list[Category]:
    result = await db.scalars(
        select(Category)
        .where(Category.is_active.is_(True))
        .options(
            selectinload(Category.products).selectinload(Product.variants),
            selectinload(Category.products).selectinload(Product.images),
            selectinload(Category.products)
            .selectinload(Product.modifier_groups)
            .selectinload(ModifierGroup.options),
        )
        .order_by(Category.display_order, Category.id)
    )
    categories = list(result.unique())
    for category in categories:
        category.products = sorted(
            (product for product in category.products if product.is_available),
            key=lambda product: (product.display_order, product.id),
        )
        for product in category.products:
            product.variants = sorted(
                (variant for variant in product.variants if variant.is_available),
                key=lambda variant: (variant.display_order, variant.id),
            )
            product.images = sorted(
                product.images, key=lambda image: (image.display_order, image.id)
            )
            product.modifier_groups = sorted(product.modifier_groups, key=lambda group: group.id)
            for group in product.modifier_groups:
                group.options = sorted(
                    (option for option in group.options if option.is_available),
                    key=lambda option: (option.display_order, option.id),
                )
    return categories
