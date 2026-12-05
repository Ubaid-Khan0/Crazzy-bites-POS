from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from redis.asyncio import Redis

from app.api.dependencies import AppSettings, DbSession, get_owner_session, require_csrf
from app.core.security import verify_password
from app.models.accounts import Admin, AdminSession, AuditLog
from app.schemas.owner_auth import (
    MessageResponse,
    OwnerLoginRequest,
    OwnerLoginResponse,
    OwnerOtpRequest,
    OwnerProfileResponse,
    OwnerReauthenticateRequest,
)
from app.services.owner_auth import begin_login, complete_login
from app.services.rate_limit import enforce_rate_limit

router = APIRouter(prefix="/owner/auth", tags=["owner-auth"])
CurrentOwner = Annotated[tuple[Admin, AdminSession], Depends(get_owner_session)]


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/login", response_model=OwnerLoginResponse, status_code=status.HTTP_202_ACCEPTED)
async def login(
    payload: OwnerLoginRequest, request: Request, db: DbSession, settings: AppSettings
) -> OwnerLoginResponse:
    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        await enforce_rate_limit(
            redis,
            f"rl:owner-login:{client_ip(request) or 'unknown'}",
            settings.AUTH_LOGIN_LIMIT,
            settings.AUTH_LOGIN_WINDOW_SECONDS,
        )
    finally:
        await redis.aclose()
    challenge = await begin_login(db, settings, payload.email, payload.password, client_ip(request))
    return OwnerLoginResponse(
        challenge_id=challenge.id, expires_in_seconds=settings.OWNER_OTP_TTL_SECONDS
    )


@router.post("/verify", response_model=OwnerProfileResponse)
async def verify(
    payload: OwnerOtpRequest,
    request: Request,
    response: Response,
    db: DbSession,
    settings: AppSettings,
) -> Admin:
    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        await enforce_rate_limit(
            redis,
            f"rl:owner-otp:{client_ip(request) or 'unknown'}:{payload.challenge_id}",
            settings.AUTH_OTP_LIMIT,
            settings.AUTH_OTP_WINDOW_SECONDS,
        )
    finally:
        await redis.aclose()
    admin, token, csrf = await complete_login(
        db,
        settings,
        payload.challenge_id,
        payload.code,
        client_ip(request),
        request.headers.get("user-agent"),
    )
    secure = settings.APP_ENV != "development"
    response.set_cookie(
        settings.OWNER_SESSION_COOKIE,
        token,
        max_age=settings.OWNER_SESSION_TTL_SECONDS,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        settings.CSRF_COOKIE,
        csrf,
        max_age=settings.OWNER_SESSION_TTL_SECONDS,
        httponly=False,
        secure=secure,
        samesite="strict",
        path="/",
    )
    return admin


@router.get("/me", response_model=OwnerProfileResponse)
async def me(owner: CurrentOwner) -> Admin:
    return owner[0]


@router.post(
    "/reauthenticate",
    response_model=MessageResponse,
    dependencies=[Depends(require_csrf)],
)
async def reauthenticate(
    payload: OwnerReauthenticateRequest,
    owner: CurrentOwner,
    db: DbSession,
    settings: AppSettings,
) -> MessageResponse:
    admin, session = owner
    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        await enforce_rate_limit(
            redis,
            f"rl:owner-reauth:{session.id}",
            settings.AUTH_LOGIN_LIMIT,
            settings.AUTH_LOGIN_WINDOW_SECONDS,
        )
    finally:
        await redis.aclose()
    if not verify_password(admin.password_hash, payload.password):
        raise HTTPException(status_code=401, detail="Invalid password")
    now = datetime.now(UTC)
    session.fresh_reauthenticated_at = now
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            event_type="owner.reauthenticated",
            target_type="admin_session",
            target_id=session.id,
            created_at=now,
        )
    )
    await db.commit()
    return MessageResponse(message="Reauthentication confirmed")


@router.post(
    "/logout", response_model=MessageResponse, dependencies=[Depends(require_csrf)]
)
async def logout(
    owner: CurrentOwner, response: Response, db: DbSession, settings: AppSettings
) -> MessageResponse:
    admin, session = owner
    now = datetime.now(UTC)
    session.revoked_at = now
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            event_type="owner.logout",
            target_type="admin_session",
            target_id=session.id,
            created_at=now,
        )
    )
    await db.commit()
    response.delete_cookie(settings.OWNER_SESSION_COOKIE, path="/")
    response.delete_cookie(settings.CSRF_COOKIE, path="/")
    return MessageResponse(message="Logged out")
