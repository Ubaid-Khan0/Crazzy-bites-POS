from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import FulfillmentType, PaymentMethod


class DeliveryZoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    fee: Decimal


class CheckoutOptionsResponse(BaseModel):
    delivery_zones: list[DeliveryZoneResponse]
    payment_methods: list[PaymentMethod]


class CheckoutRequest(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    customer_phone: str = Field(min_length=7, max_length=32)
    customer_email: str | None = Field(default=None, max_length=320)
    fulfillment_type: FulfillmentType
    payment_method: PaymentMethod
    delivery_zone_id: int | None = Field(default=None, gt=0)
    address_line_1: str | None = Field(default=None, max_length=255)
    address_line_2: str | None = Field(default=None, max_length=255)
    area: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)
    customer_notes: str | None = Field(default=None, max_length=1000)

    @field_validator("customer_name", "address_line_1", "address_line_2", "area", "city")
    @classmethod
    def trim_text(cls, value: str | None) -> str | None:
        return value.strip() if value else None

    @field_validator("customer_email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        value = value.strip().casefold()
        if "@" not in value:
            raise ValueError("invalid email address")
        return value

    @model_validator(mode="after")
    def validate_fulfillment_fields(self) -> "CheckoutRequest":
        if self.fulfillment_type == FulfillmentType.DELIVERY:
            if (
                not self.delivery_zone_id
                or not self.address_line_1
                or not self.area
                or not self.city
            ):
                raise ValueError("delivery zone and address are required for delivery")
        elif self.delivery_zone_id is not None:
            raise ValueError("delivery zone is only valid for delivery orders")
        if self.payment_method != PaymentMethod.COD:
            raise ValueError("selected payment method is not available")
        return self


class OrderReceiptResponse(BaseModel):
    public_reference: str
    order_status: str
    payment_status: str
    fulfillment_type: str
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal


class OrderTrackingRequest(BaseModel):
    public_reference: str = Field(min_length=6, max_length=32)
    phone: str = Field(min_length=7, max_length=32)


class OrderTrackingResponse(OrderReceiptResponse):
    created_at: str
