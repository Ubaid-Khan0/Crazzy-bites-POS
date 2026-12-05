from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import OrderStatus, PaymentStatus


class OwnerOrderListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_reference: str
    customer_name: str
    customer_phone: str
    fulfillment_type: str
    order_status: str
    payment_status: str
    total: Decimal
    created_at: datetime


class OwnerOrderListResponse(BaseModel):
    items: list[OwnerOrderListItem]
    total: int


class OwnerOrderOptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    group_name: str
    option_name: str
    price_adjustment: Decimal


class OwnerOrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_name: str
    variant_name: str | None
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    options: list[OwnerOrderOptionResponse]


class OwnerOrderDetailResponse(OwnerOrderListItem):
    customer_email: str | None
    address_line_1: str | None
    address_line_2: str | None
    area: str | None
    city: str | None
    customer_notes: str | None
    subtotal: Decimal
    delivery_fee: Decimal
    items: list[OwnerOrderItemResponse]


class OwnerOrderStatusUpdate(BaseModel):
    status: OrderStatus
    customer_visible_note: str | None = Field(default=None, max_length=500)
    internal_note: str | None = Field(default=None, max_length=500)


class OwnerDashboardSummary(BaseModel):
    pending_orders: int
    active_orders: int
    unpaid_orders: int
    completed_today: int


class OwnerOrderFilters(BaseModel):
    status: OrderStatus | None = None
    payment_status: PaymentStatus | None = None
