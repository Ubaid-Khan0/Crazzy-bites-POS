from datetime import datetime, time
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import PaymentStatus


class OwnerPaymentResponse(BaseModel):
    id: int
    order_id: int
    order_reference: str
    customer_name: str
    method: str
    status: str
    amount: Decimal
    rejection_reason: str | None
    has_proof: bool
    created_at: datetime


class PaymentStatusUpdate(BaseModel):
    status: PaymentStatus
    rejection_reason: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def require_rejection_reason(self) -> "PaymentStatusUpdate":
        if self.status == PaymentStatus.REJECTED and not self.rejection_reason:
            raise ValueError("rejection reason is required")
        return self


class DeliveryZoneInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    minimum_distance_km: Decimal = Field(ge=0, max_digits=8, decimal_places=2)
    maximum_distance_km: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    fee: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    is_active: bool = True

    @model_validator(mode="after")
    def validate_range(self) -> "DeliveryZoneInput":
        if self.maximum_distance_km <= self.minimum_distance_km:
            raise ValueError("maximum distance must exceed minimum distance")
        return self


class DeliveryZoneOwnerResponse(DeliveryZoneInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


class OperatingHourInput(BaseModel):
    weekday: int = Field(ge=0, le=6)
    opens_at: time | None = None
    closes_at: time | None = None
    is_closed: bool = False

    @model_validator(mode="after")
    def validate_times(self) -> "OperatingHourInput":
        if not self.is_closed and (self.opens_at is None or self.closes_at is None):
            raise ValueError("opening and closing times are required")
        if not self.is_closed and self.opens_at == self.closes_at:
            raise ValueError("opening and closing times must differ")
        return self


class OperatingHourResponse(OperatingHourInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


class OwnerOperationsSettings(BaseModel):
    delivery_zones: list[DeliveryZoneOwnerResponse]
    operating_hours: list[OperatingHourResponse]


class OperatingHoursUpdate(BaseModel):
    days: list[OperatingHourInput] = Field(min_length=7, max_length=7)

    @model_validator(mode="after")
    def require_all_weekdays(self) -> "OperatingHoursUpdate":
        if {day.weekday for day in self.days} != set(range(7)):
            raise ValueError("all seven weekdays are required exactly once")
        return self
