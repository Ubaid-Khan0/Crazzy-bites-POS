from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import hashes_match, keyed_hash, random_otp, random_token, verify_password
from app.models.accounts import Admin, AdminSession, AuditLog, OtpVerification
from app.services.email import send_owner_login_code

INVALID_CREDENTIALS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password"
)


async def begin_login(
    db: AsyncSession, settings: Settings, email: str, password: str, ip_address: str | None
) -> OtpVerification:
    admin = await db.scalar(select(Admin).where(Admin.normalized_email == email))
    if admin is None or not admin.is_active or not verify_password(admin.password_hash, password):
        raise INVALID_CREDENTIALS

    now = datetime.now(UTC)
    await db.execute(
        update(OtpVerification)
        .where(
            OtpVerification.subject_type == "admin",
            OtpVerification.subject_id == admin.id,
            OtpVerification.purpose == "login",
            OtpVerification.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )
    code = random_otp()
    challenge = OtpVerification(
        subject_type="admin",
        subject_id=admin.id,
        purpose="login",
        code_hash=keyed_hash(code, settings.APP_SECRET_KEY),
        attempts=0,
        resend_count=0,
        expires_at=now + timedelta(seconds=settings.OWNER_OTP_TTL_SECONDS),
    )
    db.add(challenge)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            event_type="owner.login_password_accepted",
            ip_address=ip_address,
            created_at=now,
        )
    )
    await db.flush()
    try:
        await send_owner_login_code(settings, admin.email, code)
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=503, detail="Unable to deliver login code") from None
    await db.commit()
    return challenge


async def complete_login(
    db: AsyncSession,
    settings: Settings,
    challenge_id: int,
    code: str,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[Admin, str, str]:
    challenge = await db.scalar(
        select(OtpVerification).where(OtpVerification.id == challenge_id).with_for_update()
    )
    now = datetime.now(UTC)
    if (
        challenge is None
        or challenge.subject_type != "admin"
        or challenge.purpose != "login"
        or challenge.consumed_at is not None
        or challenge.expires_at.replace(tzinfo=UTC) <= now
        or challenge.attempts >= settings.OWNER_OTP_MAX_ATTEMPTS
    ):
        raise HTTPException(status_code=401, detail="Invalid or expired login code")

    challenge.attempts += 1
    if not hashes_match(challenge.code_hash, code, settings.APP_SECRET_KEY):
        await db.commit()
        raise HTTPException(status_code=401, detail="Invalid or expired login code")

    admin = await db.get(Admin, challenge.subject_id)
    if admin is None or not admin.is_active:
        raise HTTPException(status_code=401, detail="Invalid or expired login code")

    session_token = random_token()
    csrf_token = random_token()
    challenge.consumed_at = now
    db.add(
        AdminSession(
            admin_id=admin.id,
            token_hash=keyed_hash(session_token, settings.APP_SECRET_KEY),
            ip_address=ip_address,
            user_agent=(user_agent or "")[:512] or None,
            last_seen_at=now,
            expires_at=now + timedelta(seconds=settings.OWNER_SESSION_TTL_SECONDS),
            fresh_reauthenticated_at=now,
        )
    )
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            event_type="owner.login_succeeded",
            ip_address=ip_address,
            created_at=now,
        )
    )
    await db.commit()
    return admin, session_token, csrf_token
