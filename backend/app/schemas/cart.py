from decimal import Decimal

from pydantic import BaseModel, Field


class AddCartItemRequest(BaseModel):
    product_id: int = Field(gt=0)
    variant_id: int | None = Field(default=None, gt=0)
    option_ids: list[int] = Field(default_factory=list, max_length=30)
    quantity: int = Field(ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemOptionResponse(BaseModel):
    id: int
    group_name: str
    name: str
    price_adjustment: Decimal


class CartItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    variant_id: int | None
    variant_name: str | None
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    options: list[CartItemOptionResponse]


class CartResponse(BaseModel):
    id: int
    items: list[CartItemResponse]
    subtotal: Decimal
