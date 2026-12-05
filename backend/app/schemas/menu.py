from decimal import Decimal

from pydantic import BaseModel, ConfigDict, computed_field


class ProductImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alt_text: str

    @computed_field
    @property
    def url(self) -> str:
        return f"/api/v1/menu/images/{self.id}"


class ModifierOptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_adjustment: Decimal


class ModifierGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    minimum_selections: int
    maximum_selections: int
    options: list[ModifierOptionResponse]


class ProductVariantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_adjustment: Decimal


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None
    base_price: Decimal
    is_featured: bool
    images: list[ProductImageResponse]
    variants: list[ProductVariantResponse]
    modifier_groups: list[ModifierGroupResponse]


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    products: list[ProductResponse]


class MenuResponse(BaseModel):
    categories: list[CategoryResponse]
