import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.schemas.owner_menu import ModifierGroupInput
from app.services.owner_menu import slugify


def test_slugify_normalizes_owner_supplied_name() -> None:
    assert slugify("  Spicy Chicken & Fries  ") == "spicy-chicken-fries"


def test_slugify_rejects_name_without_slug_characters() -> None:
    with pytest.raises(HTTPException):
        slugify("---")


def test_modifier_bounds_cannot_exceed_options() -> None:
    with pytest.raises(ValidationError):
        ModifierGroupInput(
            name="Required choice",
            minimum_selections=1,
            maximum_selections=2,
            options=[{"name": "One option"}],
        )
