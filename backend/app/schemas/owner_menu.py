from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.menu import ProductImageResponse


class VariantInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price_adjustment: Decimal = Field(
        default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2
    )
    display_order: int = Field(default=0, ge=0)
    is_available: bool = True


class ModifierOptionInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    price_adjustment: Decimal = Field(
        default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2
    )
    display_order: int = Field(default=0, ge=0)
    is_available: bool = True


class ModifierGroupInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    minimum_selections: int = Field(default=0, ge=0, le=30)
    maximum_selections: int = Field(default=1, ge=1, le=30)
    options: list[ModifierOptionInput] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def validate_selection_bounds(self) -> "ModifierGroupInput":
        if self.minimum_selections > self.maximum_selections:
            raise ValueError("minimum selections cannot exceed maximum selections")
        if self.maximum_selections > len(self.options):
            raise ValueError("maximum selections cannot exceed available options")
        return self


class CategoryInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str | None = Field(default=None, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    display_order: int = Field(default=0, ge=0)
    is_active: bool = True


class CategoryPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    slug: str | None = Field(default=None, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    display_order: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ProductInput(BaseModel):
    category_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=160)
    slug: str | None = Field(default=None, max_length=180, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    description: str | None = Field(default=None, max_length=5000)
    base_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    display_order: int = Field(default=0, ge=0)
    is_featured: bool = False
    is_available: bool = True
    variants: list[VariantInput] = Field(default_factory=list, max_length=50)
    modifier_group_ids: list[int] = Field(default_factory=list, max_length=30)


class ProductPatch(BaseModel):
    category_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=1, max_length=160)
    slug: str | None = Field(default=None, max_length=180, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    description: str | None = Field(default=None, max_length=5000)
    base_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    display_order: int | None = Field(default=None, ge=0)
    is_featured: bool | None = None
    is_available: bool | None = None
    variants: list[VariantInput] | None = Field(default=None, max_length=50)
    modifier_group_ids: list[int] | None = Field(default=None, max_length=30)


class OwnerVariantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price_adjustment: Decimal
    display_order: int
    is_available: bool


class OwnerModifierOptionResponse(OwnerVariantResponse):
    pass


class OwnerModifierGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    minimum_selections: int
    maximum_selections: int
    options: list[OwnerModifierOptionResponse]


class OwnerProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category_id: int
    name: str
    slug: str
    description: str | None
    base_price: Decimal
    display_order: int
    is_featured: bool
    is_available: bool
    variants: list[OwnerVariantResponse]
    modifier_groups: list[OwnerModifierGroupResponse]
    images: list[ProductImageResponse]


class OwnerCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str
    display_order: int
    is_active: bool


class OwnerMenuResponse(BaseModel):
    categories: list[OwnerCategoryResponse]
    products: list[OwnerProductResponse]
    modifier_groups: list[OwnerModifierGroupResponse]
