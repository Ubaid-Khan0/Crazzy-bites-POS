from app.models.enums import OrderStatus
from app.services.owner_orders import TRANSITIONS


def test_pending_order_can_only_enter_approved_states() -> None:
    assert TRANSITIONS[OrderStatus.PENDING] == {
        OrderStatus.CONFIRMED,
        OrderStatus.REJECTED,
        OrderStatus.CANCELLED,
    }


def test_terminal_order_states_have_no_transitions() -> None:
    assert OrderStatus.COMPLETED not in TRANSITIONS
    assert OrderStatus.CANCELLED not in TRANSITIONS
    assert OrderStatus.REJECTED not in TRANSITIONS
