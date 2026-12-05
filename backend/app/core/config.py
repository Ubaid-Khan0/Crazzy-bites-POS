from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_ENV: str = "development"
    APP_DEBUG: bool = False
    APP_SECRET_KEY: str = Field(min_length=32)
    API_V1_PREFIX: str = "/api/v1"
    FRONTEND_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ]
    DATABASE_URL: str
    REDIS_URL: str = "redis://127.0.0.1:6379/0"
    PRIVATE_UPLOAD_ROOT: Path = Path("./uploads/private")
    MAX_PAYMENT_PROOF_BYTES: int = 5 * 1024 * 1024
    MAX_PRODUCT_IMAGE_BYTES: int = 8 * 1024 * 1024
    MAX_PRODUCT_IMAGE_PIXELS: int = 24_000_000
    MAX_PROFILE_IMAGE_BYTES: int = 2 * 1024 * 1024
    MAX_PROFILE_IMAGE_PIXELS: int = 12_000_000
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str | None = None
    SMTP_USE_TLS: bool = True
    OWNER_SESSION_COOKIE: str = "cb_owner_session"
    CSRF_COOKIE: str = "cb_csrf"
    CUSTOMER_SESSION_COOKIE: str = "cb_customer_session"
    CUSTOMER_CSRF_COOKIE: str = "cb_customer_csrf"
    CUSTOMER_SESSION_TTL_SECONDS: int = 30 * 24 * 60 * 60
    OWNER_SESSION_TTL_SECONDS: int = 8 * 60 * 60
    OWNER_FRESH_AUTH_TTL_SECONDS: int = 10 * 60
    OWNER_OTP_TTL_SECONDS: int = 10 * 60
    OWNER_OTP_MAX_ATTEMPTS: int = 5
    AUTH_LOGIN_LIMIT: int = 5
    AUTH_LOGIN_WINDOW_SECONDS: int = 15 * 60
    AUTH_OTP_LIMIT: int = 8
    AUTH_OTP_WINDOW_SECONDS: int = 15 * 60
    GUEST_CART_COOKIE: str = "cb_guest_cart"
    GUEST_CART_TTL_SECONDS: int = 7 * 24 * 60 * 60
    CART_MAX_ITEM_QUANTITY: int = 50
    ORDER_CREATE_LIMIT: int = 5
    ORDER_CREATE_WINDOW_SECONDS: int = 15 * 60
    GUEST_TRACKING_LIMIT: int = 20
    GUEST_TRACKING_WINDOW_SECONDS: int = 15 * 60

    @field_validator("FRONTEND_ORIGINS", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("APP_SECRET_KEY")
    @classmethod
    def reject_placeholder_secret(cls, value: str) -> str:
        if value.startswith("replace-with") and __import__("os").getenv("APP_ENV") == "production":
            raise ValueError("APP_SECRET_KEY must be replaced in production")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
