import pytest
from fastapi import HTTPException

from app.models.menu import ModifierGroup, ModifierOption, Product, ProductVariant
from app.services.cart import validate_selection


def product_with_required_modifier() -> Product:
    product = Product(
        id=1,
        category_id=1,
        name="Configured product",
        slug="configured-product",
        base_price="100.00",
        display_order=0,
        is_featured=False,
        is_available=True,
    )
    product.variants = [
        ProductVariant(
            id=10,
            product_id=1,
            name="Configured variant",
            price_adjustment="20.00",
            is_available=True,
        )
    ]
    group = ModifierGroup(
        id=20, name="Required choice", minimum_selections=1, maximum_selections=1
    )
    group.options = [
        ModifierOption(
            id=30,
            modifier_group_id=20,
            name="Configured option",
            price_adjustment="5.00",
            is_available=True,
        )
    ]
    product.modifier_groups = [group]
    return product


def test_validate_selection_accepts_owned_available_choices() -> None:
    variant, options = validate_selection(product_with_required_modifier(), 10, [30])

    assert variant is not None and variant.id == 10
    assert [option.id for option in options] == [30]


def test_validate_selection_requires_minimum_choices() -> None:
    with pytest.raises(HTTPException) as error:
        validate_selection(product_with_required_modifier(), None, [])

    assert error.value.status_code == 422


def test_validate_selection_rejects_unrelated_option() -> None:
    with pytest.raises(HTTPException) as error:
        validate_selection(product_with_required_modifier(), None, [999])

    assert error.value.status_code == 422
