from enum import StrEnum


class AccountType(StrEnum):
    OWNER = "owner"
    CUSTOMER = "customer"


class FulfillmentType(StrEnum):
    DELIVERY = "delivery"
    PICKUP = "pickup"


class OrderStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    READY_FOR_PICKUP = "ready_for_pickup"
    OUT_FOR_DELIVERY = "out_for_delivery"
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLATION_REQUESTED = "cancellation_requested"
    CANCELLED = "cancelled"


class PaymentMethod(StrEnum):
    COD = "cod"
    JAZZCASH = "jazzcash"
    EASYPAISA = "easypaisa"


class PaymentStatus(StrEnum):
    UNPAID = "unpaid"
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    REJECTED = "rejected"
    REFUNDED = "refunded"
