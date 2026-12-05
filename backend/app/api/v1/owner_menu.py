from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.api.dependencies import AppSettings, DbSession, get_owner_session, require_csrf
from app.models.accounts import Admin, AdminSession
from app.schemas.menu import ProductImageResponse
from app.schemas.owner_menu import (
    CategoryInput,
    CategoryPatch,
    ModifierGroupInput,
    OwnerCategoryResponse,
    OwnerMenuResponse,
    OwnerModifierGroupResponse,
    OwnerProductResponse,
    ProductInput,
    ProductPatch,
)
from app.services.owner_menu import (
    add_product_image,
    create_category,
    create_product,
    owner_menu,
    save_modifier_group,
    update_category,
    update_product,
)

router = APIRouter(prefix="/owner/menu", tags=["owner-menu"])
CurrentOwner = Annotated[tuple[Admin, AdminSession], Depends(get_owner_session)]
Csrf = Annotated[None, Depends(require_csrf)]


@router.get("", response_model=OwnerMenuResponse)
async def get_owner_menu(_: CurrentOwner, db: DbSession) -> OwnerMenuResponse:
    return await owner_menu(db)


@router.post(
    "/categories", response_model=OwnerCategoryResponse, status_code=status.HTTP_201_CREATED
)
async def add_category(
    payload: CategoryInput, owner: CurrentOwner, db: DbSession, _: Csrf
) -> OwnerCategoryResponse:
    return OwnerCategoryResponse.model_validate(
        await create_category(db, owner[0], payload)
    )


@router.patch("/categories/{category_id}", response_model=OwnerCategoryResponse)
async def edit_category(
    category_id: int,
    payload: CategoryPatch,
    owner: CurrentOwner,
    db: DbSession,
    _: Csrf,
) -> OwnerCategoryResponse:
    return OwnerCategoryResponse.model_validate(
        await update_category(db, owner[0], category_id, payload)
    )


@router.post(
    "/products", response_model=OwnerProductResponse, status_code=status.HTTP_201_CREATED
)
async def add_product(
    payload: ProductInput, owner: CurrentOwner, db: DbSession, _: Csrf
) -> OwnerProductResponse:
    return OwnerProductResponse.model_validate(await create_product(db, owner[0], payload))


@router.patch("/products/{product_id}", response_model=OwnerProductResponse)
async def edit_product(
    product_id: int,
    payload: ProductPatch,
    owner: CurrentOwner,
    db: DbSession,
    _: Csrf,
) -> OwnerProductResponse:
    return OwnerProductResponse.model_validate(
        await update_product(db, owner[0], product_id, payload)
    )


@router.post(
    "/modifier-groups",
    response_model=OwnerModifierGroupResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_modifier_group(
    payload: ModifierGroupInput, owner: CurrentOwner, db: DbSession, _: Csrf
) -> OwnerModifierGroupResponse:
    group = await save_modifier_group(db, owner[0], payload)
    return OwnerModifierGroupResponse.model_validate(group)


@router.put("/modifier-groups/{group_id}", response_model=OwnerModifierGroupResponse)
async def edit_modifier_group(
    group_id: int,
    payload: ModifierGroupInput,
    owner: CurrentOwner,
    db: DbSession,
    _: Csrf,
) -> OwnerModifierGroupResponse:
    group = await save_modifier_group(db, owner[0], payload, group_id)
    return OwnerModifierGroupResponse.model_validate(group)


@router.post(
    "/products/{product_id}/images",
    response_model=ProductImageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_product_image(
    product_id: int,
    owner: CurrentOwner,
    db: DbSession,
    settings: AppSettings,
    _: Csrf,
    image: Annotated[UploadFile, File()],
    alt_text: Annotated[str, Form(min_length=1, max_length=255)],
) -> ProductImageResponse:
    saved = await add_product_image(
        db, settings, owner[0], product_id, image, alt_text
    )
    return ProductImageResponse.model_validate(saved)
