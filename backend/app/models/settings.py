from __future__ import annotations

from datetime import time
from decimal import Decimal

from sqlalchemy import Boolean, Integer, Numeric, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class RestaurantSetting(TimestampMixin, Base):
    __tablename__ = "restaurant_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(120), unique=True)
    value: Mapped[str | None] = mapped_column(Text)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")


class OperatingHour(TimestampMixin, Base):
    __tablename__ = "operating_hours"

    id: Mapped[int] = mapped_column(primary_key=True)
    weekday: Mapped[int] = mapped_column(Integer, unique=True)
    opens_at: Mapped[time | None] = mapped_column(Time)
    closes_at: Mapped[time | None] = mapped_column(Time)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")


class DeliveryZone(TimestampMixin, Base):
    __tablename__ = "delivery_zones"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    minimum_distance_km: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), default=0, server_default="0"
    )
    maximum_distance_km: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    fee: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
