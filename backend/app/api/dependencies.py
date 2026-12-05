from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.security import keyed_hash
from app.db.session import get_db_session
from app.models.accounts import Admin, AdminSession, Customer, CustomerSession

DbSession = Annotated[AsyncSession, Depends(get_db_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]


async def get_owner_session(
    request: Request, db: DbSession, settings: AppSettings
) -> tuple[Admin, AdminSession]:
    token = request.cookies.get(settings.OWNER_SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    session = await db.scalar(
        select(AdminSession).where(
            AdminSession.token_hash == keyed_hash(token, settings.APP_SECRET_KEY),
            AdminSession.revoked_at.is_(None),
            AdminSession.expires_at > datetime.now(UTC),
        )
    )
    if session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    admin = await db.get(Admin, session.admin_id)
    if admin is None or not admin.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return admin, session


async def require_csrf(request: Request, settings: AppSettings) -> None:
    csrf_cookie = request.cookies.get(settings.CSRF_COOKIE)
    csrf_header = request.headers.get("X-CSRF-Token")
    if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF token")


async def get_customer_session(
    request: Request, db: DbSession, settings: AppSettings
) -> tuple[Customer, CustomerSession]:
    token = request.cookies.get(settings.CUSTOMER_SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    session = await db.scalar(
        select(CustomerSession).where(
            CustomerSession.token_hash == keyed_hash(token, settings.APP_SECRET_KEY),
            CustomerSession.revoked_at.is_(None),
            CustomerSession.expires_at > datetime.now(UTC),
        )
    )
    if session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    customer = await db.get(Customer, session.customer_id)
    if customer is None or not customer.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return customer, session


async def require_customer_csrf(request: Request, settings: AppSettings) -> None:
    cookie = request.cookies.get(settings.CUSTOMER_CSRF_COOKIE)
    header = request.headers.get("X-CSRF-Token")
    if not cookie or not header or cookie != header:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF token")


async def require_fresh_owner(
    owner: Annotated[tuple[Admin, AdminSession], Depends(get_owner_session)],
    settings: AppSettings,
) -> tuple[Admin, AdminSession]:
    fresh_at = owner[1].fresh_reauthenticated_at
    if fresh_at is None or fresh_at.replace(tzinfo=UTC) < datetime.now(UTC) - timedelta(
        seconds=settings.OWNER_FRESH_AUTH_TTL_SECONDS
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Fresh reauthentication required",
        )
    return owner
