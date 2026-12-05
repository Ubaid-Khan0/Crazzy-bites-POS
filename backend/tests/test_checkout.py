import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.enums import FulfillmentType, PaymentMethod
from app.schemas.checkout import CheckoutRequest
from app.services.checkout import normalize_phone


def test_phone_normalization_preserves_international_prefix() -> None:
    assert normalize_phone("+92 300 123-4567") == "+923001234567"


def test_phone_normalization_rejects_short_value() -> None:
    with pytest.raises(HTTPException):
        normalize_phone("123")


def test_delivery_requires_zone_and_address() -> None:
    with pytest.raises(ValidationError):
        CheckoutRequest(
            customer_name="Test customer",
            customer_phone="03001234567",
            fulfillment_type=FulfillmentType.DELIVERY,
            payment_method=PaymentMethod.COD,
        )


def test_pickup_rejects_delivery_zone() -> None:
    with pytest.raises(ValidationError):
        CheckoutRequest(
            customer_name="Test customer",
            customer_phone="03001234567",
            fulfillment_type=FulfillmentType.PICKUP,
            payment_method=PaymentMethod.COD,
            delivery_zone_id=1,
        )
