import pytest
from pydantic import ValidationError

from app.models.enums import PaymentStatus
from app.schemas.owner_operations import DeliveryZoneInput, OperatingHoursUpdate
from app.services.owner_operations import PAYMENT_TRANSITIONS


def test_payment_transitions_keep_payment_state_separate() -> None:
    assert PAYMENT_TRANSITIONS[PaymentStatus.PENDING_VERIFICATION] == {
        PaymentStatus.VERIFIED,
        PaymentStatus.REJECTED,
    }
    assert PAYMENT_TRANSITIONS[PaymentStatus.VERIFIED] == {PaymentStatus.REFUNDED}


def test_delivery_zone_requires_increasing_distance() -> None:
    with pytest.raises(ValidationError):
        DeliveryZoneInput(
            name="Invalid",
            minimum_distance_km="10",
            maximum_distance_km="5",
            fee="100",
        )


def test_operating_hours_require_every_weekday() -> None:
    with pytest.raises(ValidationError):
        OperatingHoursUpdate(days=[])
