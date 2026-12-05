from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.dependencies import AppSettings, DbSession
from app.models.menu import Product, ProductImage
from app.schemas.menu import MenuResponse
from app.services.menu import get_public_menu
from app.services.owner_menu import product_image_path

router = APIRouter(prefix="/menu", tags=["menu"])


@router.get("", response_model=MenuResponse)
async def menu(db: DbSession) -> MenuResponse:
    return MenuResponse(categories=await get_public_menu(db))


@router.get("/images/{image_id}", response_class=FileResponse)
async def product_image(image_id: int, db: DbSession, settings: AppSettings) -> FileResponse:
    image = await db.scalar(
        select(ProductImage)
        .where(ProductImage.id == image_id)
        .options(selectinload(ProductImage.product).selectinload(Product.category))
    )
    if (
        image is None
        or not image.product.is_available
        or not image.product.category.is_active
    ):
        raise HTTPException(status_code=404, detail="Image not found")
    path = product_image_path(settings, image)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path, media_type="image/webp")
